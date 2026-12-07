import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class UnifiedWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / "app.py").read_text(encoding="utf-8")
        cls.page = (ROOT / "static" / "autopilot-workspace.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "static" / "autopilot-workspace-live.js").read_text(encoding="utf-8")
        cls.premium = (ROOT / "static" / "autopilot-workspace-premium.css").read_text(encoding="utf-8")
        cls.chat_page = (ROOT / "static" / "autopilot-chat.html").read_text(encoding="utf-8")
        cls.chat_script = (ROOT / "static" / "autopilot-chat.js").read_text(encoding="utf-8")
        cls.chat_css = (ROOT / "static" / "autopilot-chat.css").read_text(encoding="utf-8")

    def test_opportunity_cards_show_real_rank_with_crisp_images(self):
        self.assertIn("bestTopicImage", self.script)
        self.assertIn("hqdefault.jpg", self.script)
        self.assertIn("viral-rank-badge", self.script)
        self.assertIn("🔥", self.script)
        self.assertIn("Verified Viralizer signal", self.script)
        self.assertIn("BRAND FIT", self.script)
        self.assertIn("Select this topic", self.script)
        self.assertIn(".viral-rank-badge", self.premium)
        self.assertIn(".brand-fit strong", self.premium)
        self.assertIn("button:focus-visible", self.premium)

    def test_onboarding_can_enter_full_chat_creation(self):
        self.assertIn('data-creation-mode="chat"', self.page)
        self.assertIn("Full AI Chat", self.page)
        self.assertIn("location.assign('/autopilot-chat?welcome=1')", self.script)

    def test_chat_is_a_shared_project_creation_workspace(self):
        self.assertIn("Creation journey", self.chat_page)
        self.assertIn("How do you want to start?", self.chat_script)
        for entry in ("Find trends for me", "Image to video", "Video to video", "URL to video", "Promote my business", "Start with an idea"):
            self.assertIn(entry, self.chat_script)
        self.assertIn("YOUR SELECTED CATEGORY", self.chat_script)
        self.assertIn("HOTTEST WORLDWIDE", self.chat_script)
        self.assertIn("Best opportunities for your brand", self.chat_script)
        self.assertIn("Approve & generate all ", self.chat_script)
        self.assertIn("Animate all ${group.length} scenes", self.chat_script)
        self.assertIn("waitForAnimations", self.chat_script)
        self.assertIn("All ${count} animated scenes are complete", self.chat_script)
        self.assertIn("Assemble final video", self.chat_script)
        self.assertIn("hook:'Hook'", self.chat_script)
        self.assertIn("Review every detail", self.chat_script)
        self.assertIn("latest={rank_opportunities:-1,create_concepts:-1}", self.chat_script)
        self.assertIn("data-confirm-batch", self.chat_script)
        self.assertIn("/api/site-url/analyze", self.chat_script)
        self.assertIn("/api/thumbnail/prompts", self.chat_script)
        self.assertIn("/api/autopilot/opportunities/rank", self.chat_script)
        self.assertIn("Creation journey", self.chat_page)
        self.assertIn("viralizer.activeProject", self.chat_script)
        self.assertIn("approval_cards", self.chat_script)
        self.assertIn("confirm_provider_cost", self.chat_script)
        self.assertIn("tool-executions/${ids[i]}/confirm", self.chat_script)
        self.assertIn('/tool-executions/{execution_id}/confirm', self.app)
        self.assertIn("action-card", self.chat_css)
        self.assertIn("creation-grid", self.chat_css)
        self.assertNotIn("Authorized AI tools", self.chat_page)
        self.assertIn("image-rendering:auto", self.premium)

    def test_chat_removes_cross_account_stale_project_context(self):
        self.assertIn("validateActiveProject", self.chat_script)
        self.assertIn("localStorage.removeItem('viralizer.activeProject')", self.chat_script)
        self.assertIn("/project context was not found/i", self.chat_script)
        self.assertIn("active_project_context_id:''", self.chat_script)

    def test_chat_cost_confirmation_uses_database_allowed_status(self):
        store = (ROOT / "conversation" / "store.py").read_text(encoding="utf-8")
        migration = (ROOT / "migrations" / "20261112110000_conversation_foundation.sql").read_text(encoding="utf-8")
        self.assertIn("approval_status='confirmed'", store)
        self.assertIn("'not_required','required','confirmed','rejected'", migration)
        self.assertNotIn("approval_status='approved'", store)

    def test_separate_workspace_route_preserves_existing_product(self):
        self.assertIn('@app.get("/autopilot-workspace")', self.app)
        self.assertIn('"autopilot-workspace.html"', self.app)
        self.assertIn("LIVE UNIFIED WORKSPACE", self.page)
        self.assertIn("provider costs and publishing require approval", self.page)

    def test_workspace_video_previews_are_lazy_and_bounded(self):
        creatorthon = (ROOT / "static" / "creatorthon-workspace.html").read_text(encoding="utf-8")
        self.assertIn('data-video-src=', creatorthon)
        self.assertIn('preload="none"', creatorthon)
        self.assertIn('MAX_VIDEO_LOADS=3', creatorthon)
        self.assertIn('IntersectionObserver', creatorthon)

    def test_workspace_database_reads_do_not_block_health_checks(self):
        self.assertIn('await asyncio.to_thread(workspace, ROOT, user)', self.app)
        self.assertIn('await asyncio.to_thread(list_participant_videos, ROOT, limit=1000)', self.app)
        self.assertIn('await asyncio.to_thread(get_youtube_connection', self.app)

    def test_single_journey_replaces_customer_facing_modes(self):
        for step in ("Choose topic", "Create", "Produce", "Approve", "Learn"):
            self.assertIn(step, self.page)
        self.assertNotIn("Chat Mode", self.page)
        self.assertNotIn("Hybrid Mode", self.page)
        self.assertNotIn("UI Mode", self.page)

    def test_contextual_assistant_covers_each_stage(self):
        for context in ("Topic advisor", "Creative editor", "Production helper", "Approval guide", "Growth analyst"):
            self.assertIn(context, self.script)
        self.assertIn("Ask Viralizer", self.page)
        self.assertIn("Tool actions are audited", self.page)
        self.assertIn("/api/conversations/", self.script)

    def test_real_workflow_is_approval_and_provenance_protected(self):
        self.assertIn("I approve this exact content", self.page)
        self.assertIn("/api/autopilot/publications/approve", self.script)
        self.assertIn("/submit", self.script)
        self.assertIn("SIMULATED DATA — NOT SOCIAL PERFORMANCE", self.script)
        self.assertIn("/api/autopilot/concepts/", self.script)
        self.assertNotIn("demo/publications", self.script)

    def test_confirmed_profile_survives_reload(self):
        self.assertIn("state.profile?.status === 'confirmed'", self.script)
        self.assertIn("state.profile?.confirmed_at", self.script)
        self.assertIn("cleanUrl.searchParams.delete('onboarding')", self.script)

    def test_saved_project_images_and_publish_retry_survive_reload(self):
        self.assertIn('/api/autopilot/projects/current', self.script)
        self.assertIn('Your saved project has been restored.', self.script)
        self.assertIn('renderProductionKeyframes()', self.script)
        self.assertIn('assetMatchesPost(asset, post)', self.script)
        self.assertIn('@app.get("/api/autopilot/projects/current")', self.app)
        self.assertIn('renderRestoredProduction()', self.script)
        self.assertIn('Saved final video restored', self.script)

    def test_projects_screen_lists_saved_customer_videos(self):
        self.assertIn('@app.get("/api/autopilot/projects")', self.app)
        self.assertIn("loadProjects()", self.script)
        self.assertIn("/api/autopilot/projects", self.script)
        self.assertIn("project-video", self.script)
        self.assertIn("prepare-publication", self.script)
        self.assertIn("Publish this video", self.script)
        self.assertIn("Every saved video and its real publishing status", self.page)

    def test_sidebar_video_is_persisted_to_chat_with_publish_controls(self):
        self.assertIn('@app.post("/api/autopilot/sidebar-video-chat")', self.app)
        self.assertIn("syncCreationChat('started')", self.script)
        self.assertIn("syncCreationChat('completed', state.asset)", self.script)
        self.assertGreaterEqual(self.script.count("syncCreationChat('completed', state.asset)"), 2)
        self.assertIn("existing_message", self.app)
        self.assertIn("async function finalizeConcept(post)", self.script)
        self.assertIn("/finalize/status", self.script)
        self.assertIn('"tool": "finalize_video"', self.app)
        self.assertIn('"publish_ready": True', self.app)
        self.assertIn('"source": "sidebar_create_video"', self.app)

    def test_active_page_survives_refresh_and_browser_navigation(self):
        self.assertIn("url.searchParams.set('view', name)", self.script)
        self.assertIn("history.replaceState", self.script)
        self.assertIn("history.pushState", self.script)
        self.assertIn("window.addEventListener('popstate'", self.script)
        self.assertIn("historyMode: 'replace'", self.script)

    def test_keyframes_and_identity_photos_use_durable_storage(self):
        self.assertIn('autopilot_keyframes/{customer_id}/{concept_id}/{filename}', self.app)
        self.assertIn('autopilot_user_photos/{customer_id}/{photo_id}.png', self.app)
        self.assertIn('await restore_object_file(reference_path', self.app)
        self.assertIn('await restore_object_file(user_photo_path', self.app)

    def test_concept_generation_uses_supported_platform(self):
        self.assertIn("platform: 'instagram'", self.script)
        self.assertNotIn("platform: 'instagram_reels'", self.script)

    def test_workspace_reuses_verified_v3_viral_rank(self):
        self.assertIn("def _v3_viral_rank", self.app)
        self.assertIn("def _v3_cached_topics", self.app)
        self.assertIn("list_cached_category_topics", self.app)
        self.assertIn("AUTOPILOT_V3_CACHE_STALE_SECONDS", self.app)
        self.assertIn('source["viral_rank_source"] = "v3_mcp_cache"', self.app)
        self.assertIn("V3's last verified Viralizer MCP topics and real Viral Rank", self.script)

    def test_keyframes_require_visible_review_before_animation(self):
        self.assertIn('id="productionKeyframes"', self.page)
        self.assertIn('id="approveKeyframes"', self.page)
        self.assertLess(self.page.index('id="keyframeReview"'), self.page.index('id="screen-produce"'))
        self.assertIn("Generate three keyframe images", self.page)
        self.assertIn("renderProductionKeyframes", self.script)
        self.assertIn("if (!state.keyframesApproved)", self.script)
        self.assertIn("data-regenerate-keyframe", self.script)

    def test_keyframe_generation_has_a_visible_wait_state(self):
        self.assertIn('id="imageGenerationStatus"', self.page)
        self.assertIn('id="imageElapsed"', self.page)
        self.assertIn("Estimated total time", self.page)
        self.assertIn("startImageTimer", self.script)
        self.assertIn("Typical time per image", self.script)
        self.assertIn("Your three images are already ready below.", self.script)

    def test_user_photo_can_drive_private_identity_generation(self):
        self.assertIn('id="userPhotoInput"', self.page)
        self.assertIn('id="useUserPhoto"', self.page)
        self.assertIn("permission to use this photo", self.page)
        self.assertIn("/api/autopilot/user-photos", self.script)
        self.assertIn("user_photo_id", self.script)
        self.assertIn("USER PHOTO IDENTITY LOCK", self.app)
        self.assertIn("Regenerate all three with my photo", self.script)
        self.assertIn("startImageTimer(); updateImageTimer(scene)", self.script)

    def test_video_production_has_elapsed_time_and_scene_status(self):
        self.assertIn('id="productionElapsed"', self.page)
        self.assertIn('id="productionSceneStrip"', self.page)
        self.assertIn("ESTIMATED TOTAL", self.page)
        self.assertIn("startProductionTimer", self.script)
        self.assertIn("stopProductionTimer", self.script)

    def test_topic_cards_use_one_real_image_surface(self):
        self.assertIn("topicFallbackImage", self.script)
        self.assertIn("/static/category-images/", self.script)
        self.assertNotIn('<div class="topic-top">', self.script)

    def test_login_leads_into_autopilot_onboarding(self):
        self.assertIn("Create content people stop for.", self.app)
        self.assertIn("Continue with Google", self.app)
        self.assertIn("Continue with Apple", self.app)
        self.assertIn("Continue with email", self.app)
        self.assertIn("Create account", self.app)
        self.assertIn('action="/auth/email"', self.app)
        self.assertIn('"/auth/email", "/about"', self.app)
        self.assertIn("Passwords are salted and hashed", self.app)
        self.assertIn("Sign-in could not continue.", self.app)
        self.assertIn("Email authentication rejected: reason=%s", self.app)
        self.assertIn('"/autopilot-workspace?view=today" if profile_confirmed', self.app)
        self.assertIn('"/autopilot-workspace?onboarding=1"', self.app)
        self.assertIn("forceOnboarding", self.script)

    def test_onboarding_chat_and_form_share_one_profile(self):
        for field in ("onboardName", "onboardEmail", "onboardWebsite", "onboardSocial"):
            self.assertIn(f'id="{field}"', self.page)
        self.assertIn('id="onboardingChatForm"', self.page)
        self.assertIn("onboardingQuestions", self.script)
        self.assertIn("updateOnboardingReadiness", self.script)
        self.assertIn('"account_profile"', self.app)
        self.assertIn("social_urls: $('#onboardSocial').value.trim()", self.script)

    def test_onboarding_creation_modes_route_into_existing_workflow(self):
        for mode in ("quick", "guided", "advanced"):
            self.assertIn(f'data-creation-mode="{mode}"', self.page)
        self.assertIn("state.creationMode === 'quick'", self.script)
        self.assertIn("await selectTopic(state.opportunities[0].id)", self.script)
        self.assertIn("state.creationMode === 'guided'", self.script)
        self.assertIn("Advanced Studio is ready", self.script)
        self.assertIn("localStorage.setItem('viralizer_creation_mode'", self.script)

    def test_workspace_profile_menu_has_logout(self):
        self.assertIn('id="userMenuToggle"', self.page)
        self.assertIn('href="/logout?next=/login"', self.page)
        self.assertIn("aria-expanded", self.script)
        self.assertIn('LOGOUT_COOKIE = "viralizer_logged_out"', self.app)
        self.assertIn('EMAIL_AUTH_COOKIE = "viralizer_email_session"', self.app)
        self.assertIn('response.set_cookie(EMAIL_AUTH_COOKIE, token', self.app)
        self.assertIn('response.delete_cookie(EMAIL_AUTH_COOKIE', self.app)
        self.assertIn('response.delete_cookie(LOGOUT_COOKIE', self.app)
        self.assertNotIn('request.cookies.get(LOGOUT_COOKIE) == "1"', self.app)
        self.assertIn('response.set_cookie(AUTH_COOKIE, "logged-out"', self.app)

    def test_workspace_uses_consistent_svg_navigation_icons(self):
        self.assertGreaterEqual(self.page.count('<svg viewBox="0 0 24 24"'), 12)
        for legacy_icon in ("<i>⌂</i>", "<i>▣</i>", "<i>⚙</i>", ">♢</button>"):
            self.assertNotIn(legacy_icon, self.page)

    def test_topic_loading_has_large_progress_animation_and_verified_rank_fast_path(self):
        self.assertIn("topic-discovery-loader", self.script)
        self.assertIn("topicLoadingTime", self.script)
        self.assertIn("Verifying Viral Rank evidence", self.script)
        self.assertIn('source["viral_rank_source"] = "mcp_hot_topics"', self.app)
        self.assertIn("No current worldwide topic passed your confirmed brand-relevance checks", self.app)
        self.assertIn("No verified trend matches your brand right now", self.script)

    def test_home_supports_five_real_inspiration_entry_points(self):
        for mode in ('trend', 'upload', 'url', 'business', 'idea'):
            self.assertIn(f'data-inspiration="{mode}"', self.page)
        self.assertIn('/api/site-url/analyze', self.script)
        self.assertIn('/api/thumbnail/prompts', self.script)
        self.assertIn('/api/autopilot/opportunities/rank', self.script)
        self.assertIn("Analyzing image", self.script)
        intelligence = (ROOT / "autopilot_intelligence.py").read_text(encoding="utf-8")
        self.assertIn('topic.get("user_directed")', intelligence)
        self.assertIn("Source-grounding evidence", intelligence)
        self.assertIn("topicRefreshSeq", self.script)
        self.assertIn("requestSeq !== state.topicRefreshSeq", self.script)

    def test_workspace_has_responsive_mobile_navigation(self):
        premium = (ROOT / "static" / "autopilot-workspace-premium.css").read_text(encoding="utf-8")
        self.assertIn('class="mobile-nav"', self.page)
        self.assertIn('@media(max-width:780px)', premium)
        self.assertIn('grid-template-columns:repeat(5,1fr)', premium)
        self.assertIn(".mobile-nav [data-screen]", self.script)


if __name__ == "__main__":
    unittest.main()
