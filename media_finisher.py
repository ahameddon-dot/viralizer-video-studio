import asyncio, io, json, os, re, shutil, subprocess, tempfile, uuid
from pathlib import Path
from urllib.parse import unquote, urlparse, urlunparse
import httpx
from PIL import Image

class MediaFinisherError(RuntimeError): pass
VOICES={"alloy","ash","ballad","coral","echo","fable","onyx","nova","sage","shimmer","verse","marin","cedar"}

def _normalize_media_url(url: str) -> str:
    parsed = urlparse(str(url))
    if parsed.hostname == "media.pixverse.ai" and "%2f" in parsed.path.lower():
        parsed = parsed._replace(path=unquote(parsed.path))
    return urlunparse(parsed)


def _media_url_candidates(url: str) -> list[str]:
    """Keep PixVerse's returned URL intact, with a decoded-path fallback."""
    original = str(url)
    normalized = _normalize_media_url(original)
    return list(dict.fromkeys((original, normalized)))


def _media_request_headers(url: str) -> dict[str, str]:
    if urlparse(str(url)).hostname == "media.pixverse.ai":
        return {
            "User-Agent": "Mozilla/5.0 (compatible; Viralizer/1.0)",
            "Referer": "https://app.pixverse.ai/",
            "Origin": "https://app.pixverse.ai",
            "Accept": "video/mp4,video/*;q=0.9,*/*;q=0.5",
        }
    return {}


async def _download(url, path):
    parsed=urlparse(str(url))
    if parsed.scheme != "https" or not parsed.hostname: raise MediaFinisherError("The generated video URL is invalid.")
    last_error = None
    delays = (0, 3, 7, 15)
    candidates = _media_url_candidates(str(url))
    async with httpx.AsyncClient(timeout=90,follow_redirects=True) as client:
        for attempt, delay in enumerate(delays):
            if delay:
                await asyncio.sleep(delay)
            for candidate in candidates:
                try:
                    async with client.stream("GET",candidate,headers=_media_request_headers(candidate)) as response:
                        response.raise_for_status(); size=0
                        with path.open("wb") as output:
                            async for chunk in response.aiter_bytes():
                                size+=len(chunk)
                                if size>250*1024*1024: raise MediaFinisherError("The generated video is larger than 250 MB.")
                                output.write(chunk)
                    return
                except httpx.HTTPStatusError as exc:
                    last_error = exc
                    if exc.response.status_code != 404:
                        raise MediaFinisherError(f"Could not download the generated video: {exc}") from exc
                except httpx.HTTPError as exc:
                    last_error = exc
                    if attempt == len(delays) - 1:
                        raise MediaFinisherError(f"Could not download the generated video: {exc}") from exc
    raise MediaFinisherError(
        "The video is complete, but its media file is not available yet. "
        "Please retry this completed job in a moment; no new video credit is required."
    ) from last_error

def _speech_retryable(status_code: int | None) -> bool:
    return status_code is None or status_code == 429 or status_code >= 500


async def _speech(text, voice, path, instructions=None):
    key=os.getenv("OPENAI_API_KEY","").strip()
    if not key: raise MediaFinisherError("OPENAI_API_KEY is required to add speech.")
    if voice not in VOICES: raise MediaFinisherError("The selected narration voice is not supported.")
    payload={"model":os.getenv("OPENAI_TTS_MODEL","gpt-4o-mini-tts"),"voice":voice,"input":text[:4096],"instructions":instructions or "Speak clearly and energetically for a short social video. Keep a natural pace.","response_format":"mp3"}
    last_error = None
    async with httpx.AsyncClient(timeout=90) as client:
        for attempt, delay in enumerate((0, 2, 5)):
            if delay:
                await asyncio.sleep(delay)
            try:
                response=await client.post("https://api.openai.com/v1/audio/speech",headers={"Authorization":f"Bearer {key}"},json=payload)
                response.raise_for_status()
                path.write_bytes(response.content)
                return
            except httpx.HTTPStatusError as exc:
                last_error = exc
                if not _speech_retryable(exc.response.status_code) or attempt == 2:
                    try: detail=exc.response.json().get("error",{}).get("message","")
                    except ValueError: detail=""
                    raise MediaFinisherError(detail or "OpenAI could not generate the narration.") from exc
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt == 2:
                    raise MediaFinisherError(f"Could not connect to the speech service: {exc}") from exc
    raise MediaFinisherError("OpenAI could not generate the narration.") from last_error


async def prepare_scene_audio(
    source: Path,
    output: Path,
    *,
    narration: str = "",
    preserve_existing_audio: bool = False,
    voice: str = "coral",
    duration: float = 5.0,
) -> None:
    """Normalize one scene and give it exactly one correctly timed audio stream."""
    if not shutil.which("ffmpeg"):
        raise MediaFinisherError("FFmpeg is not installed on the server.")
    with tempfile.TemporaryDirectory(prefix="viralizer-scene-audio-") as name:
        temp = Path(name)
        audio = None
        if narration.strip() and not preserve_existing_audio:
            audio = temp / "speech.mp3"
            await _speech(
                narration.strip(), voice, audio,
                instructions=f"Deliver this line naturally within {max(1, duration):g} seconds. Do not announce scene numbers or production notes.",
            )
        cmd = ["ffmpeg", "-y", "-threads", "1", "-i", str(source)]
        if preserve_existing_audio:
            cmd += ["-map", "0:v:0", "-map", "0:a:0", "-t", str(duration)]
        elif audio:
            cmd += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-af", "apad", "-shortest"]
        else:
            cmd += ["-f", "lavfi", "-t", str(duration), "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
        cmd += [
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(output),
        ]
        completed = await asyncio.to_thread(subprocess.run, cmd, capture_output=True, text=True)
        if completed.returncode or not output.is_file():
            raise MediaFinisherError("Could not prepare synchronized scene audio.")

def _escape_drawtext(value):
    return (value.replace("\\", "\\\\")
                 .replace(":", "\\:")
                 .replace("'", "\\'")
                 .replace("%", "\\%")
                 .replace(",", "\\,")
                 .replace("[", "\\[")
                 .replace("]", "\\]"))

def _ffmpeg(video, output, audio, logo, overlay_text="", overlay_position="bottom-center", overlay_color="white", secondary_logo=None):
    if not shutil.which("ffmpeg"): raise MediaFinisherError("FFmpeg is not installed on the server.")
    dimensions=_media_info(video)
    video_width=max(2,int(dimensions.get("width") or 0))
    video_height=max(2,int(dimensions.get("height") or 0))
    logo_width=max(96,min(240,round(video_width*.16)))
    margin_x=max(18,round(video_width*.035))
    margin_y=max(18,round(video_height*.035))
    # The Studio runs alongside the API on a 512 MiB instance. FFmpeg/x264's
    # automatic thread count can allocate hundreds of megabytes for a vertical
    # 1080p encode and trigger an OOM restart. A single bounded encoder/filter
    # thread is slower but keeps assembly reliable without lowering quality.
    cmd=["ffmpeg","-y","-threads","1","-filter_threads","1","-filter_complex_threads","1","-i",str(video)]
    if audio: cmd += ["-i",str(audio)]
    next_input=1
    audio_index=None
    logo_index=None
    secondary_logo_index=None
    if audio:
        audio_index=next_input
        next_input+=1
    if logo:
        logo_index=next_input
        next_input+=1
        cmd += ["-i",str(logo)]
    if secondary_logo:
        secondary_logo_index=next_input
        cmd += ["-i",str(secondary_logo)]
    font_candidates=[Path("C:/Windows/Fonts/arial.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf")]
    font_path=next((item for item in font_candidates if item.is_file()),None)
    font_value=str(font_path).replace("\\", "/").replace(":", "\\:") if font_path else ""
    font_setting=f"fontfile='{font_value}'" if font_path else "font='sans'"
    filters=[]; video_input="[0:v]"
    if logo:
        filters += [f"[{logo_index}:v]scale={logo_width}:-1[logo]", f"{video_input}[logo]overlay=W-w-{margin_x}:{margin_y}:format=auto[vlogo]"]
        video_input="[vlogo]"
    if secondary_logo:
        filters += [f"[{secondary_logo_index}:v]scale='min(180,iw)':'-1'[brandlogo]", f"{video_input}[brandlogo]overlay=28:28:format=auto[vbrand]"]
        video_input="[vbrand]"
    if overlay_text:
        positions={
            "top-left":("28","28"), "top-center":("(w-text_w)/2","28"), "top-right":("w-text_w-28","28"),
            "center":("(w-text_w)/2","(h-text_h)/2"),
            "bottom-left":("28","h-text_h-28"), "bottom-center":("(w-text_w)/2","h-text_h-28"), "bottom-right":("w-text_w-28","h-text_h-28"),
        }
        x,y=positions.get(overlay_position,positions["bottom-center"])
        safe_text=_escape_drawtext(overlay_text)
        filters.append(f"{video_input}drawtext={font_setting}:text='{safe_text}':fontcolor={overlay_color}:fontsize=48:line_spacing=12:box=1:boxcolor=black@0.58:boxborderw=16:x={x}:y={y}[vtext]")
        video_input="[vtext]"
    if filters: cmd += ["-filter_complex",";".join(filters),"-map",video_input]
    else: cmd += ["-map","0:v:0"]
    cmd += (["-map",f"{audio_index}:a:0","-af","apad","-shortest"] if audio else ["-map","0:a?","-shortest"])
    cmd += ["-c:v","libx264","-threads","1","-x264-params","threads=1:lookahead_threads=1","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-profile:v","main","-level:v","3.1","-tag:v","avc1","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",str(output)]
    completed=subprocess.run(cmd,capture_output=True,text=True)
    if completed.returncode: raise MediaFinisherError("Could not add the selected speech, logo, or text overlay to the video.")


def _media_info(path: Path) -> dict:
    if not shutil.which("ffprobe"): raise MediaFinisherError("FFprobe is not installed on the server.")
    completed=subprocess.run(
        ["ffprobe","-v","error","-show_entries","format=duration:stream=codec_type,width,height","-of","json",str(path)],
        capture_output=True,text=True,
    )
    if completed.returncode: raise MediaFinisherError("Could not inspect a video before adding the Viralizer outro.")
    try:data=json.loads(completed.stdout or "{}")
    except ValueError as exc: raise MediaFinisherError("Could not inspect a video before adding the Viralizer outro.") from exc
    video=next((item for item in data.get("streams",[]) if item.get("codec_type")=="video"),{})
    return {
        "width":int(video.get("width") or 0), "height":int(video.get("height") or 0),
        "duration":max(.1,float((data.get("format") or {}).get("duration") or 0)),
        "audio":any(item.get("codec_type")=="audio" for item in data.get("streams",[])),
    }


def _append_outro(video: Path, outro: Path, output: Path) -> None:
    if not shutil.which("ffmpeg"): raise MediaFinisherError("FFmpeg is not installed on the server.")
    if not outro.is_file(): raise MediaFinisherError("The Viralizer outro video is not installed on the server.")
    main_info,outro_info=_media_info(video),_media_info(outro)
    width,height=main_info["width"],main_info["height"]
    if width<2 or height<2: raise MediaFinisherError("The generated video dimensions could not be read.")
    width-=width%2;height-=height%2
    cmd=["ffmpeg","-y","-threads","1","-filter_threads","1","-filter_complex_threads","1","-i",str(video),"-i",str(outro)]
    filters=[]
    for index,label in ((0,"v0"),(1,"v1")):
        filters.append(
            f"[{index}:v:0]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30,"
            f"format=yuv420p,setpts=PTS-STARTPTS[{label}]"
        )
    next_input=2
    for index,(info,label) in enumerate(((main_info,"a0"),(outro_info,"a1"))):
        if info["audio"]:
            source=f"[{index}:a:0]"
        else:
            cmd += ["-f","lavfi","-t",str(info["duration"]),"-i","anullsrc=r=48000:cl=stereo"]
            source=f"[{next_input}:a:0]";next_input+=1
        filters.append(f"{source}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS[{label}]")
    filters.append("[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    cmd += ["-filter_complex",";".join(filters),"-map","[v]","-map","[a]","-c:v","libx264","-threads","1","-x264-params","threads=1:lookahead_threads=1","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-profile:v","main","-level:v","3.1","-tag:v","avc1","-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-movflags","+faststart",str(output)]
    completed=subprocess.run(cmd,capture_output=True,text=True)
    if completed.returncode: raise MediaFinisherError("Could not append the Viralizer outro to the finished video.")


async def finish_video(video_url, narration, voice, logo_bytes, overlay_text="", overlay_position="bottom-center", overlay_color="white", secondary_logo_bytes=None, source_path=None, append_outro=True):
    folder=Path(os.getenv("APP_DATA_DIR",str(Path(__file__).parent/"data")))/"finished_videos"; folder.mkdir(parents=True,exist_ok=True)
    # Viralizer branding is a server-side invariant. Callers cannot omit or
    # replace this primary mark; uploaded/customer logos remain secondary.
    mandatory_logo=Path(__file__).parent/"static"/"viralizer-original-logo.png"
    if not mandatory_logo.is_file(): raise MediaFinisherError("The required Viralizer logo is not installed on the server.")
    mandatory_logo_bytes=mandatory_logo.read_bytes()
    if secondary_logo_bytes is None and logo_bytes and logo_bytes != mandatory_logo_bytes:
        secondary_logo_bytes=logo_bytes
    logo_bytes=mandatory_logo_bytes
    output=folder/f"viralizer-{uuid.uuid4().hex}.mp4"
    with tempfile.TemporaryDirectory(prefix="viralizer-finish-") as name:
        temp=Path(name); video=temp/"source.mp4"
        already_finished=source_path is None and str(video_url).startswith('/api/finished-video/')
        if source_path is not None:
            shutil.copy2(Path(source_path),video)
        elif str(video_url).startswith('/api/finished-video/'):
            filename=Path(str(video_url)).name
            if not re.fullmatch(r'viralizer-[a-f0-9]{32}\.mp4',filename): raise MediaFinisherError("The generated video URL is invalid.")
            local=folder/filename
            if not local.is_file(): raise MediaFinisherError("The generated video file was not found.")
            shutil.copy2(local,video)
        else: await _download(video_url,video)
        audio=logo=secondary_logo=None
        if narration.strip(): audio=temp/"narration.mp3"; await _speech(narration.strip(),voice,audio)
        if logo_bytes:
            logo=temp/"logo.png"
            try:
                with Image.open(io.BytesIO(logo_bytes)) as source: source.thumbnail((1000,1000),Image.Resampling.LANCZOS); source.convert("RGBA").save(logo,"PNG")
            except Exception as exc: raise MediaFinisherError("The logo could not be read as an image.") from exc
        if secondary_logo_bytes:
            secondary_logo=temp/"official-logo.png"
            try:
                with Image.open(io.BytesIO(secondary_logo_bytes)) as source: source.thumbnail((1000,1000),Image.Resampling.LANCZOS); source.convert("RGBA").save(secondary_logo,"PNG")
            except Exception as exc: raise MediaFinisherError("The official logo could not be read as an image.") from exc
        branded=temp/"branded.mp4" if not already_finished and append_outro else output
        await asyncio.to_thread(_ffmpeg,video,branded,audio,logo,overlay_text,overlay_position,overlay_color,secondary_logo)
        if not already_finished and append_outro:
            configured=os.getenv("VIRALIZER_OUTRO_PATH","").strip()
            outro=Path(configured) if configured else Path(__file__).parent/"static"/"viralizer-outro.mp4"
            await asyncio.to_thread(_append_outro,branded,outro,output)
    return output
