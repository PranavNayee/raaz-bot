# TumhePataHai — Hinglish "Did You Know?" Shorts Bot

Automated 2D cartoon-mascot fact Shorts. One rendered video is published to **Instagram Reels** and **YouTube Shorts**, each with its own caption / title / description / tags. 100% free stack: Groq + Gemini, Edge TTS, GitHub Actions, Supabase free tier.

## What it does
- **215 verified facts** in 8 categories (Space, Body, Animals, Science, India, History, Food, Mind), each a single checkable fact with a real number, date or name. Categories rotate round-robin; a fact is never repeated. Add more in `cartoon-bot/src/syllabus.py` (see `FACT_BANK_REVIEW.md`).
- **4 formats**: Fact Short (default), Myth vs Fact, Top 3, "Kya hoga agar...?". Weekly plan: 5 Fact Shorts, 1 Myth vs Fact, 1 Top 3 (`CONTENT_PLAN`).
- **Hook rules**: first spoken line ≤ 9 words, curiosity gap, no greeting; loop-friendly last line; A/B hook selection.
- **Fail-closed fact-check**: two independent AI passes check narration, on-screen text, headline, caption and bonus line against the single core fact. A script that fails twice is **never posted**; the fact is skipped and logged. An AI outage skips nothing, and after 4 rejections in a row the run stops instead of burning the bank.
- **Publisher safeguards**: slot timing, lock, no double posts. A failure on one platform never blocks or duplicates the other; only the failed platform is retried. If one platform stays down, the fact is recorded as used and you get one Telegram message.
- **Growth loop**: weekly Telegram report ranks posts (completion / watch time first, then views, shares, saves) with category + hook pattern, and feeds the best hook patterns back into the script prompts. Comment "FACT" gets a bonus fact reply.
- Mascot "Jigyasu Bot", bold DID YOU KNOW? covers/thumbnails, YouTube playlists per category, weekly compilation video.

## GitHub Secrets (Settings → Secrets and variables → Actions)
`GROQ_API_KEY` and/or `GEMINI_API_KEY`, `IG_USER_ID`, `IG_ACCESS_TOKEN`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET` (public bucket), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. No paid API is used.

## GitHub Variables (all optional)
| Variable | Default | Notes |
|---|---|---|
| `SERIES_NAME` | `TumhePataHai` | Channel name; `BRAND_TAG` follows it. Use your real handle. |
| `YT_EXPECTED_CHANNEL` | `SERIES_NAME` | The YouTube channel title the bot must be connected to (safety check). Set this if your channel title differs from `SERIES_NAME`. |
| `REVIEW_MODE` | `approve` | `approve` = you reply `/post` in Telegram; `auto` = posts by itself; `auto_unless_skip`. |
| `POST_TIME` / `POST_TIMES` / `TIMEZONE` | `08:00` / – / `Asia/Kolkata` | |
| `LANGUAGE_MODE` | `hinglish` | `english_only`, `hindi_only` also work. |
| `FB_CROSSPOST`, `FB_PAGE_ID` | off | Facebook is opt-in only. |
| `LINKS_URL`, `MASCOT`, `MUSIC`, `TTS_PROVIDER`, `GEMINI_VOICE`, `YT_PRIVACY`, `REVIEW_HOURS` | see `config.py` | |

## First-time setup (manual steps)
1. Add the secrets above. Set the variable `SERIES_NAME` (and `YT_EXPECTED_CHANNEL` if the YouTube channel title is different, e.g. still the old name).
2. **Instagram**: professional account linked to a Facebook Page, token with publish + insights permissions (`GET_NEW_TOKEN.md`). Tokens last ~60 days; the bot warns you 10 days before.
3. **YouTube**: enable YouTube Data API v3, create an OAuth client, run `python cartoon-bot/tools/youtube_auth.py` once to save `YT_REFRESH_TOKEN`. Uploads from an unverified API project stay **private** until Google's free API compliance audit passes; custom thumbnails need a phone-verified channel.
4. Edit `docs/links.html` and enable GitHub Pages (Settings → Pages → `/docs`) for the link-in-bio page; replace the YouTube/Instagram handles there with yours.
5. Run **Pre-flight check** first, then the **Daily** workflow with `dry_run = true` (renders and sends a Telegram preview, posts nothing, optional private YouTube preview). Go live only after you approve it.

## Tests
```bash
pip install -r cartoon-bot/requirements.txt   # needs ffmpeg installed
python cartoon-bot/tests/offline_test.py
```
Runs with no API keys and no network: scheduler, fact-bank integrity and rotation, all prompt templates, script validation, fail-closed fact-check, skip/outage handling, Instagram + YouTube metadata, publisher retry/duplicate protection, source lint and a real 1080×1920 render.

## Honest notes
- No niche guarantees virality; post daily for ~60 days before judging.
- Free LLMs can slip. The fact bank is curated and the checker is strict, but **skim new facts you add** before they go in.
- The fact bank has 215 entries, about 7 months at one per day. Add more before it runs out (the bot stops with a clear error instead of repeating).

## Safety
Never commit secrets or `.env` files. The offline test contacts no external service.
