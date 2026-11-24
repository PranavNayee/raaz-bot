"""Cross-post every reel to YouTube Shorts (YouTube shares ad revenue on Shorts - the main money path).
Enabled when the secrets YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN exist
(get the refresh token once with: python cartoon-bot/tools/youtube_auth.py).
NOTE: Google keeps uploads from an UNVERIFIED API project PRIVATE until the project passes YouTube's free
API compliance audit - see README 'YouTube Shorts'."""
import json, os, re, requests
from util import log, retry

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


API = "https://www.googleapis.com/youtube/v3"
PLAYLISTS = {
    "SPACE": ("Space Facts", "Hinglish Shorts about verified space and astronomy facts."),
    "BODY": ("Human Body Facts", "Verified facts about the human body."),
    "ANIMALS": ("Animal Facts", "Verified facts about animals and wildlife."),
    "INDIA": ("India Facts", "Verified facts about India, geography and institutions."),
    "SCIENCE": ("Science Facts", "Verified science facts explained in Hinglish."),
    "HISTORY": ("India Facts", "Verified history facts and timelines."),
    "FOOD": ("Science Facts", "Food science facts explained in Hinglish."),
    "MIND": ("Human Body Facts", "Brain, perception and psychology facts."),
}
CATEGORY_TAGS = {
    "SPACE": ["space facts", "astronomy", "solar system", "nasa", "universe facts", "space exploration"],
    "BODY": ["human body", "human biology", "body facts", "health facts", "medical facts", "anatomy"],
    "ANIMALS": ["animal facts", "wildlife", "biology", "nature facts", "amazing animals", "animal kingdom"],
    "SCIENCE": ["science facts", "science explained", "physics", "chemistry", "amazing science", "experiments"],
    "INDIA": ["India facts", "Indian geography", "ISRO", "incredible India", "indian history", "proud indian"],
    "HISTORY": ["history facts", "world history", "Indian history", "historical facts", "ancient history", "timeline"],
    "FOOD": ["food science", "food facts", "chemistry", "nutrition facts", "cooking science", "food myths"],
    "MIND": ["brain facts", "psychology", "human mind", "neuroscience", "psychology facts", "mental health"],
}


LINKS_DEFAULT = "https://pranavnayee.github.io/aiverse-bot/links.html"


def build_tags(tags, category):
    """Clean, comma-free tags (YouTube limits: 500 chars in total). Category tags replace any old topic tags."""
    category = str(category or "SCIENCE").upper()
    base = [re.sub(r"[^\w .+%/-]", "", str(x)).strip() for x in (tags or [])]
    allt = list(dict.fromkeys([x for x in base if x] + CATEGORY_TAGS.get(category, []) +
                              [category.lower(), "did you know", "hinglish facts", "shorts",
                               "trending", "viral facts", "facts daily"]))
    out, size = [], 0
    for tg in allt:
        if len(out) >= 15 or size + len(tg) + 1 > 450:
            break
        out.append(tg); size += len(tg) + 1
    return out


def build_description(caption, shorts=True, summary=None, freebie=None, category="SCIENCE"):
    """Shorts get summary + freebie fact + CTA + 3 hashtags. Long videos (weekly) keep their chapters untouched."""
    category = str(category or "SCIENCE").upper()
    links = os.environ.get("LINKS_URL") or LINKS_DEFAULT
    if not shorts:
        desc = str(caption or "").strip()
    else:
        summary = (summary or re.sub(r"(?m)^#.*$", "", str(caption or ""))).strip()
        hashtags = ["#DidYouKnow", "#HinglishFacts", "#" + category.title().replace(" ", "")]
        desc = "\n".join(x for x in [summary[:700], ("Fact: " + freebie[:300]) if freebie else "",
                                     "Comment FACT for one more. Follow for daily facts.",
                                     " ".join(hashtags[:3])] if x)
    if links and links not in desc:
        desc += f"\n\nMore: {links}"
    return desc[:4800]


def _lang():
    return "en" if os.environ.get("LANGUAGE_MODE") == "english_only" else "hi"


def enabled():
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def _access_token():
    r = requests.post(TOKEN_URL, data={"client_id": os.environ["YT_CLIENT_ID"],
                                       "client_secret": os.environ["YT_CLIENT_SECRET"],
                                       "refresh_token": os.environ["YT_REFRESH_TOKEN"],
                                       "grant_type": "refresh_token"}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube auth failed {r.status_code}: {r.text[:200]} (re-run tools/youtube_auth.py)")
    return r.json()["access_token"]


def _title(headline, topic):
    t = re.sub(r"[<>]", "", (headline or topic or "Tumhe pata hai?")).strip()
    t = t[:62].rstrip()
    if not t.lower().endswith("#shorts"):
        t = f"{t} #Shorts"
    return t[:70].rstrip()


def _api(method, path, tok, **kw):
    import requests as rq
    r = rq.request(method, f"{API}/{path}", headers={"Authorization": f"Bearer {tok}"}, timeout=60, **kw)
    if r.status_code >= 300:
        raise RuntimeError(f"YouTube {path} {r.status_code}: {r.text[:200]}")
    return r.json() if r.text else {}


def add_to_playlist(video_id, kind, tok=None):
    """Put the Short in its series playlist (creates the playlist the first time). Never raises."""
    if kind not in PLAYLISTS:
        return
    try:
        tok = tok or _access_token()
        title, desc = PLAYLISTS.get(str(kind or "").upper(), PLAYLISTS.get(kind, (None, None)))
        if not title:
            return
        mine = _api("GET", "playlists", tok, params={"part": "snippet", "mine": "true", "maxResults": 50}).get("items", [])
        pid = next((p["id"] for p in mine if p["snippet"]["title"] == title), None)
        if not pid:
            pid = _api("POST", "playlists", tok, params={"part": "snippet,status"},
                       json={"snippet": {"title": title, "description": desc, "defaultLanguage": _lang()},
                             "status": {"privacyStatus": "public"}})["id"]
            log("Created YouTube playlist:", title)
        import time
        for attempt in range(8):                         # a just-uploaded video is still processing (409)
            try:
                _api("POST", "playlistItems", tok, params={"part": "snippet"},
                     json={"snippet": {"playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
                log("Added to playlist:", title)
                return
            except RuntimeError as e:
                if " 409" not in str(e) or attempt == 7:
                    raise
                time.sleep(20)
    except Exception as e:
        log("Playlist step skipped:", e)


def recent_comment_threads(tok, max_results=50):
    """Top-level comments on the channel's videos, newest first."""
    me = _api("GET", "channels", tok, params={"part": "id", "mine": "true"}).get("items", [{}])[0].get("id")
    if not me:
        return me, []
    j = _api("GET", "commentThreads", tok, params={"part": "snippet,replies", "allThreadsRelatedToChannelId": me,
                                                    "maxResults": max_results, "order": "time", "textFormat": "plainText"})
    return me, j.get("items", [])


def reply(tok, parent_id, text):
    _api("POST", "comments", tok, params={"part": "snippet"},
         json={"snippet": {"parentId": parent_id, "textOriginal": text[:2000]}})


@retry(tries=3, delay=10)
def upload(video_url, caption, headline, topic, tags=(), title=None, shorts=True, category=None, summary=None, freebie=None):
    """Downloads the reel from storage and uploads it as a public Short. Returns the YouTube video id."""
    if os.path.exists(video_url):                      # local file (tests) or storage URL (normal posts)
        with open(video_url, "rb") as f:
            data = f.read()
    else:
        data = requests.get(video_url, timeout=300).content
    if len(data) < 50_000:
        raise RuntimeError("could not download the reel for YouTube")
    tok = _access_token()
    category = str(category or "SCIENCE").upper()
    desc = build_description(caption, shorts, summary=summary, freebie=freebie, category=category)
    all_tags = build_tags(tags, category)
    yt_title = (title or _title(headline, topic))
    yt_title = yt_title[:70].rstrip()
    meta = {"snippet": {"title": yt_title,
                        "description": desc,
                        "tags": all_tags,
                        "categoryId": "27", "defaultLanguage": _lang(), "defaultAudioLanguage": _lang()},
            "status": {"privacyStatus": os.environ.get("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False}}
    r = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200 or "Location" not in r.headers:
        raise RuntimeError(f"YouTube upload init failed {r.status_code}: {r.text[:300]}")
    up = requests.put(r.headers["Location"], data=data, headers={"Content-Type": "video/mp4"}, timeout=600)
    if up.status_code not in (200, 201):
        raise RuntimeError(f"YouTube upload failed {up.status_code}: {up.text[:300]}")
    vid = up.json().get("id")
    log("YouTube Short uploaded:" if shorts else "YouTube video uploaded:", vid)
    return vid


def set_thumbnail(video_id, jpg_path, tok=None):
    """Custom thumbnails need a phone-verified channel; failure is harmless."""
    try:
        tok = tok or _access_token()
        with open(jpg_path, "rb") as f:
            r = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set", params={"videoId": video_id},
                              headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/jpeg"}, data=f.read(),
                              timeout=120)
        if r.status_code >= 300:
            raise RuntimeError(f"{r.status_code}: {r.text[:200]}")
        log("Thumbnail set")
        return True
    except Exception as e:
        log("Thumbnail not set (verify your phone in YouTube Studio to unlock custom thumbnails):", e)
        return False
