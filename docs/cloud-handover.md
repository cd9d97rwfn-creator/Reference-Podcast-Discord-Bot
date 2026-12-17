# Cloud handover

The replacement is `.github/workflows/podcast-refresh.yml` on GitHub-hosted
Ubuntu, scheduled daily at 05:30 Asia/Taipei (GitHub scheduling may be delayed).
It requires repository Actions secrets `PODCAST_RSS_URL`, `OPENAI_API_KEY`, and
`DISCORD_TOKEN`; optionally set `DISCORD_ANNOUNCEMENT_CHANNEL_ID`.
Credentials must be entered as Actions secrets, never committed.

Before disabling this LaunchAgent:

1. Publish the transcription recovery changes and workflow.
2. Configure the secrets and manually dispatch the workflow on `main`.
3. Verify RSS, corpus counts, git push, cloud query deployment and, when a new
   formal episode exists, Discord announcement readback.
4. Unload the local LaunchAgent only after the cloud run succeeds, avoiding
   simultaneous database writers and duplicate announcements.

Cloud runs cache text progress and commit completed database work even when a
later pipeline step fails. Cache retention is best effort; exported Markdown
notes are also available as downloadable workflow artifacts for 90 days. Import
those into the approved Obsidian folders for long-term retention; a Mac does not
need to be awake for cloud updates, but local Obsidian import is separate.
A successful empty run does not validate paid transcription on a future episode.
