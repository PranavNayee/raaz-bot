"""YouTube admin jobs: delete <id>, playlist <id> <CATEGORY>, or post-fact <fact_index>."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import youtube, storage

tok = youtube._access_token()
ch = youtube._api("GET", "channels", tok, params={"part": "snippet", "mine": "true"})["items"][0]["snippet"]["title"]
print("Connected channel:", ch)
expected = os.environ.get("YT_EXPECTED_CHANNEL", "TumhePataHai")
if expected and ch.strip().lower() != expected.lower():
    sys.exit(f"Refusing: connected channel is {ch!r}; expected {expected!r}")
cmd, args = sys.argv[1], sys.argv[2:]

if cmd == "delete":
    for vid in args:
        youtube._api("DELETE", "videos", tok, params={"id": vid})
        print("Deleted", vid)
elif cmd in ("post-fact", "post-lesson"):
    n = int(args[0])
    history = storage.get_json("history.json", [])
    entry = next(h for h in reversed(history) if h.get("fact_idx") == n or n in (h.get("fact_indices") or []))
    if entry.get("youtube_id"):
        sys.exit(f"Fact #{n} is already on YouTube: {entry['youtube_id']}")
    slot = entry["slot"]
    names = [x for x in storage.list_names("lessons") if x.startswith(slot)]
    if not names:
        sys.exit(f"No stored video for slot {slot}")
    url = storage.public_url(f"lessons/{names[-1]}")
    topic = entry.get("topic", f"Fact {n}")
    category = entry.get("category", "SCIENCE")
    headline = f"{topic} | Did You Know? #Shorts"
    caption = (f"{headline}\n\n{entry.get('hook', '')}\n\n"
               'Comment "FACT" for one more. Follow TumhePataHai.\n\n'
               f"#didyouknow #hinglishfacts #{category.lower()}")
    vid = youtube.upload(url, caption, headline, topic, entry.get("keywords", []), category=category)
    youtube.add_to_playlist(vid, category, tok)
    entry["youtube_id"] = vid
    storage.put_json("history.json", history)
    st = youtube._api("GET", "videos", tok, params={"part": "status", "id": vid})["items"][0]["status"]
    print(f"Posted Fact #{n} to YouTube: https://youtube.com/shorts/{vid} (privacy: {st.get('privacyStatus')})")
elif cmd == "playlist":
    youtube.add_to_playlist(args[0], args[1], tok)
else:
    sys.exit(__doc__)
