"""Main fact Short generation - preserves the existing animated rendering pipeline"""
import datetime, os, random, shutil, sys, time
from util import log, retry
import config as C
import syllabus, lesson_script, edu_render, storage, notify, instagram, soundtrack, slots, publisher, tts, news

def _optimize_scene_pacing(scenes):
    """Tiny pacing polish: dense visual scenes get a short pause so viewers can read them."""
    for scene in scenes:
        scene["pause_end"] = scene["kind"] in ("compare", "flow")
        if scene["pause_end"]:
            scene["dur"] += 0.25
    return scenes

EN = C.LANGUAGE_MODE == "english_only"
BASE_TAGS = [C.BRAND_TAG, "#didyouknow", "#facts" if EN else "#hinglishfacts"]

def build_fun_fact_caption(script, topic, category="SCIENCE", is_news=False):
    headline = script.get("headline") or f"Tumhe pata hai? {topic}"
    summary = (script.get("caption_summary") or "").strip()
    ctas = [
        'Comment "FACT" for one more! 🧠 Save this reel for later 🔖',
        'Comment "FACT" if you want another mind-blowing fact! 🤯 Share with a friend!',
        'Comment "FACT" for one more surprising fact! 💡 Save & share!',
        'Comment "FACT" for the next part! 🔥 Follow for daily facts.',
        'Comment "FACT" to learn more! 🚀 Save this for later 🔖',
    ]
    cta = ctas[hash(topic) % len(ctas)]
    category_tags = {
        "SPACE": ["#space", "#astronomy"],
        "BODY": ["#humanbody", "#health"],
        "ANIMALS": ["#animals", "#wildlife"],
        "SCIENCE": ["#science", "#physics"],
        "INDIA": ["#india", "#isro"],
        "HISTORY": ["#history", "#historyfacts"],
        "FOOD": ["#food", "#foodscience"],
        "MIND": ["#brain", "#psychology"],
    }
    extra_tags = ["#trending", "#viral"] if is_news else category_tags.get(category.upper(), ["#science"])
    tags = list(dict.fromkeys(BASE_TAGS + (script.get("hashtags") or []) +
                              extra_tags + ["#" + category.lower(), "#reels", "#explore"]))[:8]
    follow_line = f"Follow @{C.SERIES_NAME.replace(' ', '').lower()} for daily facts."
    return "\n".join([headline, "", summary, "", cta, follow_line, "", " ".join(tags)])[:2200]

def generate_lesson_video(lesson, lesson_num, script):
    """Voice -> one soundtrack -> one single-pass 2D animated render. Returns (video, seconds, cover jpg)."""
    lvl = lesson.get("level")
    label = f"{lesson.get('category', 'FACT')} FACT"
    import images
    good = None
    for i, sc in enumerate(script["scenes"]):           # make the real AI images for 'image' scenes (free)
        if sc["kind"] == "image":
            try:
                sc["visual"]["path"] = good = images.generate(sc["visual"]["prompt"], f"/tmp/fact_channel_img_{i}.jpg", seed=7 + i)
            except Exception as e:
                log("Illustration skipped (reusing the previous one):", e)
                if good:
                    sc["visual"]["path"] = good
    log(f"🎬 Rendering {label}: {lesson['title']}")
    shutil.rmtree("work", ignore_errors=True)
    os.makedirs("work")

    if C.LANGUAGE_MODE == "hinglish" and tts.needs_devanagari():
        log("🗣️ Preparing Devanagari speech for proper Hindi pronunciation...")
        for sc, sp in zip(script["scenes"], lesson_script.to_speech([s["narration"] for s in script["scenes"]])):
            sc["speech"] = sp
    voices = tts.speak_scenes(script["scenes"])
    scenes = _optimize_scene_pacing([{"kind": s["kind"], "visual": s["visual"], "dur": d}
                                     for s, (_, d, _) in zip(script["scenes"], voices)])
    t, words = 0.0, []
    for sc, (_, _, ws) in zip(scenes, voices):
        sc["start"] = t
        words += [(t + a, t + b, w) for a, b, w in ws]
        t += sc["dur"]
    total = t

    log("🎵 Building soundtrack (voice + music bed + lip-sync levels)...")
    levels = soundtrack.build([v[0] for v in voices], [s["start"] for s in scenes], total, "work/mix.wav",
                              edu_render.FPS, music=C.MUSIC, music_dir=C.MUSIC_DIR,
                              voice_af=(C.VOICE_FILTER if tts.LAST == "edge" else C.VOICE_FILTER_LIGHT) if C.VOICE_FX else None,
                              sfx_at=[s["start"] for s in scenes[1:]])

    log(f"🖌️ Animating {len(scenes)} scenes, {total:.1f}s (mascot={C.MASCOT})...")
    final_video, cover = "work/final.mp4", "work/cover.jpg"
    edu_render.render_video(scenes, "work/mix.wav", levels, final_video, label, lesson.get("level", "science"),
                            words=words, mascot_on=C.MASCOT, snapshot=(cover, min(1.4, total / 2)))
    log(f"✅ Video complete: {total:.1f}s, {os.path.getsize(final_video) / 1e6:.1f} MB")
    return final_video, total, cover


DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def content_kind(slot):
    want = os.environ.get("CONTENT_TYPE", "auto").strip().lower()
    aliases = {"lesson": "fact_short", "fun_fact": "fact_short", "trick": "fact_short",
               "news": "news", "alert": "fact_short", "photo": "fact_short"}
    if want != "auto":
        return aliases.get(want, want)
    plan = C.CONTENT_PLAN if slots.index(slot) == 0 else C.CONTENT_PLAN_PM
    return plan.get(DAYS[slot.weekday()], "fact_short").strip()

MAX_SKIPS_PER_RUN = 4          # stop instead of burning the fact bank when something systematic is wrong

# How often to use trending news instead of the fact bank (0.0 = never, 1.0 = always)
NEWS_RATIO = float(os.environ.get("NEWS_RATIO", "0.4"))


def _try_news_content(history):
    """Try to build content from trending news. Returns content dict or None."""
    try:
        used_links = {h.get("news_url") for h in history if h.get("news_url")}
        used_titles = {h.get("topic", "") for h in history}
        story = news.pick(used_links=used_links, used_titles=used_titles)
        if not story:
            log("📰 No suitable trending story found — falling back to fact bank")
            return None
        # Build a fact-compatible dict from the news story
        fact = {
            "category": story.get("category", "SCIENCE"),
            "title": story["title"],
            "title_en": story["title_en"],
            "facts": story["facts"],
            "core_facts": story["facts"],
            "analogy": "",
            "keywords": story.get("keywords", ["trending"]),
            "idx": -1,  # no fact bank index
        }
        script = lesson_script.generate_fun_fact_script(fact, "fact_short")
        title = fact["title_en"] if EN else fact["title"]
        lesson = {"title": title, "title_en": fact["title_en"], "level": fact["category"].lower(),
                  "category": fact["category"]}
        caption = build_fun_fact_caption(script, title, fact["category"], is_news=True)
        log(f"📰 Trending content ready: {title}")
        return {"script": script, "lesson": lesson, "lesson_num": None, "fact_idx": -1,
                "category": fact["category"], "keywords": fact["keywords"], "fact_indices": [],
                "type": "fact_short", "level": fact["category"].lower(), "keyword": "FACT",
                "topic": title, "caption": caption, "core_facts": fact["core_facts"],
                "trick_idx": None, "alert_idx": None, "news_url": story.get("link")}
    except lesson_script.ScriptRejected as e:
        log(f"📰 Trending story rejected by fact-check: {e}")
        return None
    except Exception as e:
        log(f"📰 Trending news pipeline failed (falling back to fact bank): {e}")
        return None


def build_content(history, slot):
    """Pick content: try trending news first (based on NEWS_RATIO), then fall back to the curated fact bank.
    * a fact whose script is REJECTED by the fact-check is recorded as skipped and the next fact is tried;
    * an AI outage (RuntimeError) skips nothing - the run just fails and a backup run retries the same fact."""

    # Try trending news content first (configurable ratio)
    want_news = os.environ.get("CONTENT_TYPE", "auto").strip().lower() == "news"
    if want_news or (content_kind(slot) == "fact_short" and random.random() < NEWS_RATIO):
        log("📰 Attempting trending news content...")
        c = _try_news_content(history)
        if c:
            return c
        if want_news:
            log("📰 No news available; falling back to fact bank")

    # Seasonal theme awareness (boost relevance for current festivals/events)
    themes = syllabus.seasonal_themes(slot)
    if themes:
        log(f"🎪 Seasonal themes for {slot.strftime('%B')}: {', '.join(themes)}")

    kind = content_kind(slot)
    base_fmt = kind if kind in ("myth_fact", "top3", "what_if") else "fact_short"
    skipped = storage.get_json("skipped_facts.json", [])
    combined = list(history) + [{"type": "fact", "fact_idx": i, "category": c} for i, c in skipped]
    rejected = 0
    while True:
        fmt = base_fmt
        fact = syllabus.get_next_fact(combined)         # raises RuntimeError when the bank is exhausted
        fact_indices = [fact["idx"]]
        if fmt == "top3":
            used = syllabus._history_indices(combined)
            same = [i for i, row in enumerate(syllabus.FACT_BANK)
                    if row[0] == fact["category"] and i not in used and i != fact["idx"]]
            fact_indices += same[:2]
            if len(fact_indices) < 3:
                fmt, fact_indices = "fact_short", [fact["idx"]]
            else:
                fact["facts"] = fact["core_facts"] = " | ".join(syllabus.FACT_BANK[i][3] for i in fact_indices)
                fact["keywords"] = list(dict.fromkeys(k for i in fact_indices for k in syllabus.FACT_BANK[i][5]))
                fact["title"] = fact["title_en"] = f"Top 3 {fact['category'].title()} Facts"
        try:
            script = lesson_script.generate_fun_fact_script(fact, fmt)
            break
        except lesson_script.ScriptRejected as exc:
            rejected += 1
            log(f"⏭️ Fact skipped (failed fact-check): {fact['title_en']} - {str(exc)[:160]}")
            for idx in fact_indices:
                skipped.append([idx, fact["category"]])
                combined.append({"type": "fact", "fact_idx": idx, "category": fact["category"]})
            storage.put_json("skipped_facts.json", skipped[-syllabus.TOTAL:])
            if rejected > MAX_SKIPS_PER_RUN:
                raise RuntimeError(f"{rejected} facts in a row failed the fact-check - stopping so the fact bank is not "
                                   "burned. Check the AI providers or the fact bank, then re-run.")
    title = fact["title_en"] if EN else fact["title"]
    lesson = {"title": title, "title_en": fact["title_en"], "level": fact["category"].lower(),
              "category": fact["category"]}
    caption = build_fun_fact_caption(script, title, fact["category"], is_news=False)
    return {"script": script, "lesson": lesson, "lesson_num": None, "fact_idx": fact["idx"],
            "category": fact["category"], "keywords": fact["keywords"], "fact_indices": fact_indices, "type": fmt,
            "level": fact["category"].lower(), "keyword": "FACT", "topic": title, "caption": caption,
            "core_facts": fact["core_facts"], "trick_idx": None, "alert_idx": None, "news_url": None}

def _hook_pattern(hook):
    try:
        import growth
        return growth.hook_pattern(hook)
    except Exception:
        return "curiosity gap"


def _token_warning():
    try:
        days = instagram.token_days_left()
        if days is not None and days < 10:
            notify.text(f"⚠️ Your Instagram access token expires in {days:.0f} days. "
                        "Renew it (see GET_NEW_TOKEN.md) or posting will stop.")
    except Exception as e:
        log("Token check skipped:", e)


def fresh_start():
    """Restart fact rotation: back up and clear history + stats (old reels stay on Instagram)."""
    stamp = slots.now().strftime("%Y%m%d-%H%M%S")
    for key, empty in (("history.json", []), ("stats.json", {})):
        old = storage.get_json(key, None)
        if old:
            storage.put_json(f"backups/{stamp}-{key}", old)
        storage.put_json(key, empty)
    storage.delete("pending.json")
    storage.put_json("skipped_facts.json", [])
    log(f"🆕 Fresh start: history and stats reset (backup: backups/{stamp}-*). Fact rotation reset.")
    notify.text(f"🆕 Fresh start! The fact rotation restarts (old history backed up as backups/{stamp}-*).")


def run_lesson_generation():
    t0 = time.time()
    force_new = os.environ.get("FORCE_NEW", "false").lower() == "true"
    post_now = os.environ.get("POST_NOW", "false").lower() == "true"

    if post_now:                                    # manual "make one and post it right now"
        slot = slots.now()
        key = slot.strftime("%Y-%m-%d-now%H%M")
    if os.environ.get("FRESH_START", "false").lower() == "true":
        fresh_start()
    history = storage.get_json("history.json", [])
    pending = storage.get_json("pending.json", None)
    if not post_now:
        slot = slots.upcoming_slot(done={h.get("slot") for h in history})
        key = slots.key(slot)
    log(f"🗓️ Target slot: {slots.fmt(slot)} (key {key}, review mode: {C.REVIEW_MODE})")
    if (pending and not post_now and not force_new and pending.get("slot") != key
            and time.time() < float(pending.get("post_at", 0)) + 3 * 3600):
        log(f"✅ An earlier reel ({pending.get('slot')}) is still queued - handing over to the poster first.")
        publisher.run(wait=True)
        return
    if not force_new and not post_now:
        if any(h.get("slot") == key for h in history):
            log(f"✅ The {key} reel is already posted - nothing to do.")
            return
        if pending and pending.get("slot") == key:
            log(f"✅ The {key} reel is already made and queued - handing over to the poster.")
            publisher.run(wait=True)
            return
    if pending and pending.get("slot") != key:
        log(f"Replacing an old unposted reel for slot {pending.get('slot')}.")
        notify.text(f"ℹ️ The reel for {pending.get('slot')} was never posted; replacing it with the {key} reel.")

    try:
        import growth
        lesson_script.WINNERS = growth.winners()
        if lesson_script.WINNERS:
            log("🧠 Learning from best hooks:", lesson_script.WINNERS[:200])
    except Exception as e:
        log("Learning loop skipped:", e)
    c = build_content(history, slot)
    final_video, duration, cover = generate_lesson_video(c["lesson"], c["lesson_num"], c["script"])

    log("☁️ Uploading to Supabase...")
    stamp = slots.now().strftime("%H%M%S")
    url = storage.upload_file(final_video, f"lessons/{key}-{stamp}.mp4")
    cover_url = thumb_url = None
    try:                                                 # designed cover (reel) + thumbnail (YouTube)
        import covers
        sc0 = c["script"]["scenes"][0]
        img = next((s["visual"].get("path") for s in c["script"]["scenes"] if s["kind"] == "image" and s["visual"].get("path")), None)
        tag = "DID YOU KNOW?"
        cover, thumb = covers.make(c["script"].get("headline") or sc0["visual"].get("text") or c["topic"],
                                   "work/cover_designed.jpg", "work/thumb.jpg",
                                   accent=edu_render.LEVEL_COLOR.get(c["level"], edu_render.LEVEL_COLOR["science"]),
                                   image_path=img, emoji=sc0["visual"].get("emoji"), tag=tag)
        thumb_url = storage.upload_file(thumb, f"covers/{key}-{stamp}-yt.jpg", "image/jpeg")
    except Exception as e:
        log("Designed cover failed (using a video frame):", e)
    try:
        cover_url = storage.upload_file(cover, f"covers/{key}-{stamp}.jpg", "image/jpeg")
    except Exception as e:
        log("Cover upload failed (posting without cover):", e)

    if os.environ.get("DRY_RUN", "false").lower() == "true":
        log(f"🧪 DRY RUN - not queued or posted. Video: {url}")
        notify.video(final_video, f"🧪 Preview only (not posted): {c['topic']} ({duration:.0f}s)\n\n{c['caption'][:700]}", url)
        return

    post_at = time.time() if post_now else slot.timestamp()
    storage.put_json("pending.json", {
        "slot": key, "post_at": int(post_at), "video_url": url, "cover_url": cover_url, "caption": c["caption"],
        "topic": c["topic"], "type": c["type"], "lesson_num": c["lesson_num"], "fact_idx": c["fact_idx"],
        "fact_indices": c.get("fact_indices", [c["fact_idx"]]),
        "trick_idx": c["trick_idx"], "keyword": c["keyword"], "freebie": c["script"].get("freebie", ""),
        "news_url": c.get("news_url"), "alert_idx": c.get("alert_idx"), "thumb_url": thumb_url,
        "level": c["level"], "category": c.get("category", "SCIENCE"), "keywords": c.get("keywords", []),
        "duration": round(duration, 1), "fact_check": c["script"].get("fact_check", "pass"),
        "hook": c["script"]["scenes"][0]["narration"], "headline": c["script"].get("headline", ""),
        "summary": c["script"].get("caption_summary", ""), "hook_pattern": _hook_pattern(c["script"]["scenes"][0]["narration"]),
        "created_ts": int(time.time()), "attempts": 0, "status": "queued",
    })
    for prefix, keep in (("lessons", 30), ("covers", 30)):
        try:
            storage.cleanup(prefix, keep=keep)
        except Exception as e:
            log("Cleanup skipped:", e)

    when = "right now" if post_now or post_at <= time.time() else slots.fmt(post_at)
    how = {"auto": f"It will post automatically {when}.",
           "auto_unless_skip": f"It will post {when} unless you reply /skip.",
           "approve": f"Reply /post to publish it at {when} (or /postnow to publish immediately, /skip to discard)."}
    warn = "\n⚠️ Fact-check flagged issues - please watch before it posts." if c["script"].get("fact_check") == "warning" else ""
    notify.video(final_video, f"🎬 {c['topic']} ({duration:.0f}s)\n{how.get(C.REVIEW_MODE, how['approve'])}{warn}", url)
    _token_warning()
    log(f"✅ Reel ready in {time.time() - t0:.0f}s. Queued for {when}.")

    publisher.run(force=post_now, wait=True)       # posts now if due, or sleeps until the slot if it is close
    log(f"✅ Done in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    try:
        run_lesson_generation()
    except Exception as e:
        log(f"❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        notify.text(f"❌ Reel generation failed (a backup run will retry):\n{str(e)[:800]}")
        sys.exit(1)
