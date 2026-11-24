"""The only code path that publishes the shared fact Short to Instagram and YouTube. Shared by the generator and the poster workflow.

Guarantees:
  * posts at the slot time (sleeps until it if the job started early - GitHub cron is often hours late or skipped)
  * never posts the same reel twice: storage claim-lock + a check of the account's latest posts
  * history is written only after a SUCCESSFUL post, so a failed/skipped day never burns a lesson number
"""
import re, time, uuid, traceback
import config as C, storage, instagram, notify, slots, youtube, facebook
from util import log

MAX_ATTEMPTS = 3
CLAIM_TTL = 15 * 60


def due_at(p):
    t = float(p.get("post_at") or p.get("created_ts") or 0)
    if C.REVIEW_MODE == "auto_unless_skip":
        t = max(t, float(p.get("created_ts", 0)) + C.REVIEW_HOURS * 3600)
    return t


def _command(p):
    try:
        return notify.latest_command(int(p.get("created_ts", 0)))
    except Exception as e:
        log("Telegram command check failed (ignored):", e)
        return None


def _record(p, media_id):
    history = storage.get_json("history.json", [])
    history.append({
        "date": p.get("slot"), "slot": p.get("slot"), "type": p.get("type", "fact_short"),
        "category": p.get("category", "SCIENCE"), "keywords": p.get("keywords", []),
        "lesson_num": p.get("lesson_num"), "fact_idx": p.get("fact_idx"), "fact_indices": p.get("fact_indices", [p.get("fact_idx")]),
        "trick_idx": p.get("trick_idx"),
        "level": p.get("level"), "keyword": p.get("keyword"), "freebie": p.get("freebie", ""),
        "news_url": p.get("news_url"), "alert_idx": p.get("alert_idx"),
        "topic": p.get("topic", ""), "duration": p.get("duration"), "fact_check": p.get("fact_check"),
        "media_id": media_id, "instagram_id": media_id, "posted_ts": int(time.time()), "hook": p.get("hook", ""),
        "youtube_id": p.get("youtube_id"), "hook_pattern": p.get("hook_pattern", ""),
        "completion_rate": p.get("completion_rate"),
    })
    storage.put_json("history.json", history[-400:])


def _claim(slot_key):
    """Optimistic lock in Supabase so two overlapping jobs can't both publish."""
    cur = storage.get_json("pending.json", None)
    if not cur or cur.get("slot") != slot_key:
        log("Pending reel changed or already handled by another job.")
        return None
    if cur.get("status") == "publishing" and time.time() - cur.get("claim_ts", 0) < CLAIM_TTL:
        log("Another job is publishing this reel right now - leaving it to that job.")
        return None
    me = uuid.uuid4().hex
    cur.update(status="publishing", claim=me, claim_ts=int(time.time()))
    storage.put_json("pending.json", cur)
    time.sleep(5)
    back = storage.get_json("pending.json", None)
    if not back or back.get("claim") != me:
        log("Lost the publish lock to another job.")
        return None
    return back


def _give_up(p):
    """Retry limit reached. If a platform already has the Short, the fact counts as used (never posted again);
    otherwise the Short stays queued for a manual force_post. The owner is told exactly once."""
    status = p.get("platform_status") or {}
    live = [k for k, v in status.items() if v == "success"]
    if live:
        log(f"Giving up on the remaining platforms; live on: {', '.join(live)}. Recording the fact as used.")
        _record(p, p.get("instagram_id") or "partial")
        storage.delete("pending.json")
        notify.text(f"⚠️ {p.get('topic', 'A fact Short')} is live on {', '.join(live)} but failed {MAX_ATTEMPTS} times "
                    f"on: {', '.join(k for k, v in status.items() if v == 'failed') or 'another platform'}. "
                    "It will not be posted again; upload it manually there if you want it.")
        return "gave_up"
    log("Too many failed attempts; manual force_post is required.")
    if not p.get("gave_up_notified"):
        p["gave_up_notified"] = True
        storage.put_json("pending.json", p)
        notify.text(f"❌ {p.get('topic', 'The fact Short')} failed {MAX_ATTEMPTS} times on every platform. "
                    "It stays queued: fix the cause (token, quota), then run the Post workflow with force_post.")
    return "gave_up"


def publish(p, force=False):
    """Publish each platform independently; successful platforms are never retried."""
    if p.get("attempts", 0) >= MAX_ATTEMPTS and not force:
        return _give_up(p)
    p = _claim(p.get("slot"))
    if not p:
        return "busy"
    p.setdefault("platform_status", {})
    p.setdefault("platform_attempts", {})
    status = p["platform_status"]
    notes = []

    if status.get("instagram") != "success":
        try:
            if instagram.already_posted(p.get("caption", "")):
                status["instagram"] = "success"
                p["instagram_id"] = p.get("instagram_id") or "already-posted"
                notes.append("Instagram already had this Reel; skipped duplicate.")
            else:
                p["instagram_id"] = instagram.post_reel(p["video_url"], p["caption"], p.get("cover_url"))
                status["instagram"] = "success"
                notes.append("Instagram Reel posted.")
        except Exception as e:
            status["instagram"] = "failed"
            p["platform_attempts"]["instagram"] = p["platform_attempts"].get("instagram", 0) + 1
            notes.append(f"Instagram failed: {str(e)[:220]}")
            log("Instagram publish failed:", traceback.format_exc()[-1200:])
        p["platform_status"] = status
        p["status"] = "queued"
        p.pop("claim", None)
        storage.put_json("pending.json", p)

    if youtube.enabled() and status.get("youtube") != "success":
        try:
            category = p.get("category", "SCIENCE")
            tags = p.get("keywords", []) + [category.lower(), "did you know", "hinglish facts"]
            vid = youtube.upload(p["video_url"], p.get("caption", ""), p.get("headline"), p.get("topic"),
                                 tags, category=category, summary=p.get("summary"), freebie=p.get("freebie"))
            p["youtube_id"] = vid
            status["youtube"] = "success"
            youtube.add_to_playlist(vid, category)
            if p.get("thumb_url"):
                try:
                    import requests as rq
                    with open("/tmp/fact_channel_thumb.jpg", "wb") as fh:
                        fh.write(rq.get(p["thumb_url"], timeout=60).content)
                    youtube.set_thumbnail(vid, "/tmp/fact_channel_thumb.jpg")
                except Exception as e:
                    log("Thumbnail step skipped:", e)
            notes.append(f"YouTube Short posted: https://youtube.com/shorts/{vid}")
        except Exception as e:
            status["youtube"] = "failed"
            p["platform_attempts"]["youtube"] = p["platform_attempts"].get("youtube", 0) + 1
            notes.append(f"YouTube failed: {str(e)[:220]}")
            log("YouTube publish failed:", traceback.format_exc()[-1200:])
        p["platform_status"] = status
        p["status"] = "queued"
        p.pop("claim", None)
        storage.put_json("pending.json", p)
    elif not youtube.enabled():
        status["youtube"] = "disabled"

    if facebook.enabled() and status.get("facebook") != "success":
        try:
            facebook.post_reel(p["video_url"], p.get("caption", ""))
            status["facebook"] = "success"
            notes.append("Facebook Reel posted.")
        except Exception as e:
            status["facebook"] = "failed"
            notes.append(f"Facebook failed: {str(e)[:180]}")
        p["platform_status"] = status
        p.pop("claim", None)
        storage.put_json("pending.json", p)

    required_done = status.get("instagram") == "success" and status.get("youtube") in ("success", "disabled")
    if not required_done:
        p["attempts"] = p.get("attempts", 0) + 1
        p["status"] = "queued"
        p.pop("claim", None)
        storage.put_json("pending.json", p)
        notify.text("⚠️ One platform still needs a retry. " + " | ".join(notes))
        return "retry"

    _record(p, p.get("instagram_id", "already-posted"))
    storage.delete("pending.json")
    notify.text(f"✅ Fact Short published: {p.get('topic', '')}\n" + "\n".join(notes))
    return "posted"


def run(force=False, wait=True):
    """Post the pending reel if it is due (sleeping until the slot when it is close). Returns a status string."""
    p = storage.get_json("pending.json", None)
    if not p:
        log("Nothing pending.")
        return "nothing"
    p.setdefault("slot", p.get("date", "legacy"))
    if force:
        return publish(p, force=True)

    while True:
        cmd = _command(p)
        if cmd == "skip":
            storage.delete("pending.json")
            notify.text(f"🗑️ Discarded: {p.get('topic', 'pending reel')}")
            return "skipped"
        if cmd == "post_now":
            return publish(p)
        if C.REVIEW_MODE == "approve" and cmd != "post":
            log(f"Waiting for your /post in Telegram (slot {slots.fmt(due_at(p))}).")
            return "awaiting_approval"
        wait_s = due_at(p) - time.time()
        if wait_s <= 0:
            return publish(p)
        if not wait or wait_s > C.MAX_WAIT_MINUTES * 60:
            log(f"Not due yet - scheduled for {slots.fmt(due_at(p))} ({wait_s/3600:.1f} h from now).")
            return "not_due"
        nap = min(wait_s, 600)                     # wake every <=10 min to honour a late /skip
        log(f"Sleeping {nap/60:.1f} min - posting at {slots.fmt(due_at(p))}.")
        time.sleep(nap)
        p = storage.get_json("pending.json", None)
        if not p:
            log("Pending reel was handled elsewhere while waiting.")
            return "nothing"
        p.setdefault("slot", p.get("date", "legacy"))
