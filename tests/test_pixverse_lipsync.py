import asyncio
import sys
import types
import unittest
from unittest.mock import AsyncMock

try:
    import httpx  # noqa: F401
except ModuleNotFoundError:
    httpx_stub = types.ModuleType("httpx")
    httpx_stub.Response = type("Response", (), {})
    httpx_stub.HTTPError = type("HTTPError", (Exception,), {})
    httpx_stub.AsyncClient = type("AsyncClient", (), {})
    sys.modules["httpx"] = httpx_stub

from pixverse_client import PixVerseClient


class PixVerseLipSyncTests(unittest.TestCase):
    def test_lip_sync_uses_source_video_and_tts(self):
        client = PixVerseClient(api_key="test")
        client._post_generation = AsyncMock(return_value={"video_id": 42})
        result = asyncio.run(client.generate_lip_sync(17, "  Hello   world  "))
        self.assertEqual(result, 42)
        client._post_generation.assert_awaited_once_with(
            "video/lip_sync/generate",
            {
                "source_video_id": 17,
                "lip_sync_tts_speaker_id": "auto",
                "lip_sync_tts_content": "Hello world",
            },
        )


if __name__ == "__main__":
    unittest.main()
