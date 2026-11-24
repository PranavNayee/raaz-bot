"""Trending news for fact Shorts (free RSS feeds, no API key).
Picks ONE fresh, consumer-relevant story; its headline + summary become the ONLY facts the script may use.
Covers: science, space, tech, AI, India achievements, health, environment — anything that can trend on Instagram."""
import datetime as dt, email.utils, html, re, xml.etree.ElementTree as ET
import requests
import llm
from util import log

FEEDS = [
    # Science & Space (core)
    "https://news.google.com/rss/search?q=space+science+discovery+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=astronomy+biology+physics+discovery+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://www.nasa.gov/news-release/feed/",
    "https://www.esa.int/rssfeed/Our_Activities/Space_Science",
    # Technology & AI (trending)
    "https://news.google.com/rss/search?q=AI+artificial+intelligence+breakthrough+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=technology+innovation+gadget+new+launch+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    # India achievements & ISRO
    "https://news.google.com/rss/search?q=ISRO+India+science+achievement+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=India+world+record+discovery+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
    # Health & Body (viral potential)
    "https://news.google.com/rss/search?q=health+medical+breakthrough+study+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
    # Environment & Animals (shareable)
    "https://news.google.com/rss/search?q=environment+wildlife+animal+discovery+when:2d&hl=en-IN&gl=IN&ceid=IN:en",
    # Viral science (mind-blowing facts that trend)
    "https://news.google.com/rss/search?q=amazing+incredible+science+fact+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
]
BLOCK = re.compile(r"\b(election|vote|bjp|congress|minister|government|war|army|military|attack|terror|bomb|murder|kill|"
                   r"dead|death|suicide|rape|assault|arrest|court|lawsuit|sued|jail|crash|religio|hindu|muslim|caste|"
                   r"pakistan|israel|gaza|ukraine|russia|porn|sex|stock|shares|ipo|crypto|layoff|scam|fraud|scandal)\w*", re.I)
UA = {"User-Agent": "Mozilla/5.0 (fact-channel science reader)"}


def _text(x):
    x = html.unescape(re.sub(r"<[^>]+>", " ", x or ""))
    return re.sub(r"\s+", " ", x).strip()


def fetch(max_age_hours=18):
    items, seen = [], set()
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=max_age_hours)
    for url in FEEDS:
        try:
            r = requests.get(url, headers=UA, timeout=20)
            root = ET.fromstring(r.content)
        except Exception as e:
            log("News feed failed:", url[:60], e); continue
        for it in root.iter():
            tag = it.tag.split("}")[-1]
            if tag not in ("item", "entry"):
                continue
            def get(*names):                     # NB: childless XML elements are falsy, so never use `a or b`
                for name in names:
                    for c in it:
                        if c.tag.split("}")[-1] == name:
                            return c
                return None
            title = _text((get("title").text if get("title") is not None else ""))
            link_el = get("link")
            link = (link_el.get("href") if link_el is not None and link_el.get("href") else
                    (link_el.text if link_el is not None else "")) or ""
            summ_el = get("description", "summary", "content")
            summary = _text(summ_el.text if summ_el is not None else "")[:600]
            date_el = get("pubDate", "published", "updated")
            try:
                d = email.utils.parsedate_to_datetime(date_el.text) if date_el is not None else None
            except (TypeError, ValueError):
                try:
                    d = dt.datetime.fromisoformat(date_el.text.replace("Z", "+00:00"))
                except Exception:
                    d = None
            if not title or (d and d < cutoff) or BLOCK.search(title + " " + summary):
                continue
            k = re.sub(r"\W+", "", title.lower())[:60]
            if k in seen:
                continue
            seen.add(k)
            items.append({"title": title, "summary": summary, "link": link.strip(),
                          "date": d.strftime("%d %b %Y") if d else ""})
    log(f"News: {len(items)} candidate stories")
    return items


PICK_PROMPT = """You choose ONE trending news story for a short Instagram/YouTube fact reel for Indian students and young professionals.
Pick the story that is most VIRAL-WORTHY: surprising, shareable, easy to understand, and would make someone say "wait, really?!"
Prefer: new discoveries, world records, India achievements, space milestones, tech breakthroughs, mind-blowing science, animal discoveries.
Avoid: business/finance, lawsuits, politics, safety scares, anything vague, anything old or already well-known.
Only choose a story whose SUMMARY contains enough concrete facts for a 25-second reel. If none qualifies, choose -1.

STORIES:
{stories}

Return ONLY JSON: {{"index": <number or -1>, "title_hinglish": "short catchy Hinglish title, max 8 words",
"facts": "the 2-4 key facts, copied faithfully from that story's headline/summary only",
"why": "one line about why this will trend", "category": "SPACE|SCIENCE|BODY|ANIMALS|INDIA|HISTORY|FOOD|MIND"}}"""


def pick(used_links=(), used_titles=()):
    items = [i for i in fetch() if i["link"] not in used_links and i["title"] not in used_titles]
    rich = lambda i: len(set(re.findall(r"\w+", i["summary"].lower())) - set(re.findall(r"\w+", i["title"].lower())))
    items = sorted(items, key=rich, reverse=True)[:18]          # stories whose summary adds real facts first
    if not items:
        return None
    listing = "\n".join(f"{n}. [{i['date']}] {i['title']} -- {i['summary'][:300]}" for n, i in enumerate(items))
    try:
        res = llm.generate_json(PICK_PROMPT.format(stories=listing), temperature=0.2)
        n = int(res.get("index", -1))
    except Exception as e:
        log("News pick failed:", e); return None
    if not 0 <= n < len(items) or not str(res.get("facts", "")).strip():
        log("No suitable news story today")
        return None
    it = items[n]
    facts = f"{it['title']} ({it['date']}). {res['facts']}"
    log(f"📰 News pick: {it['title']}  ({res.get('why', '')})")
    category = str(res.get("category", "SCIENCE")).upper()
    if category not in ("SPACE", "SCIENCE", "BODY", "ANIMALS", "INDIA", "HISTORY", "FOOD", "MIND"):
        category = "SCIENCE"
    return {"title": str(res.get("title_hinglish") or it["title"])[:80], "title_en": it["title"][:120],
            "facts": facts[:900], "link": it["link"], "category": category,
            "keywords": ["trending", "latest news", category.lower(), "did you know"]}
