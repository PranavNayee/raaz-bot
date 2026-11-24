"""Instagram admin jobs (run from the 'Pre-flight check' workflow):
    post-fact <fact_index>   - re-post an already-made fact Short to Instagram (e.g. after deleting it there).
                               <fact_index> is the number of the fact in syllabus.FACT_BANK (as in history.json)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config as C, instagram, storage, notify

cmd, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
if cmd in ("post-fact", "post-lesson") and args:
    n = int(args[0])
    history = storage.get_json("history.json", [])
    entry = next((h for h in reversed(history) if h.get("fact_idx") == n or n in (h.get("fact_indices") or [])), None)
    if not entry:
        sys.exit(f"No history entry for fact {n}")
    slot_key = str(entry["slot"])
    vids = [x for x in storage.list_names("lessons") if x.startswith(slot_key)]
    covers = [x for x in storage.list_names("covers") if x.startswith(slot_key) and not x.endswith("-yt.jpg")]
    if not vids:
        sys.exit(f"No stored video for slot {slot_key} (only the newest 30 videos are kept)")
    url = storage.public_url(f"lessons/{vids[-1]}")
    cover = storage.public_url(f"covers/{covers[-1]}") if covers else None
    topic = entry.get("topic", "Fact")
    tags = " ".join(dict.fromkeys([C.BRAND_TAG, "#didyouknow", "#hinglishfacts", "#" + str(entry.get("category", "science")).lower()]))
    caption = (f"{entry.get('hook') or topic}\n\n{topic}\n\n"
               'Comment "FACT" for one more surprising fact.\n'
               f"Follow @{C.SERIES_NAME.replace(' ', '').lower()}.\n\n{tags}")
    if instagram.already_posted(caption):
        sys.exit("Already on Instagram - not posting twice.")
    media_id = instagram.post_reel(url, caption, cover)
    entry["media_id"] = media_id; entry["instagram_id"] = media_id; entry["posted_ts"] = int(time.time())
    storage.put_json("history.json", history)
    yt = f"\nYouTube: https://youtube.com/shorts/{entry['youtube_id']}" if entry.get("youtube_id") else ""
    notify.text(f"✅ Fact {n} re-posted to Instagram.{yt}")
    print(f"Posted fact {n} to Instagram: media {media_id}")
else:
    sys.exit(__doc__)
