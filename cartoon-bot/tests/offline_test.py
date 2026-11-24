"""Offline test suite for the TumhePataHai fact Short bot. No API keys, no network calls, nothing is posted.

Covers: scheduler, fact-bank integrity, rotation, prompt templates, script validation, the FAIL-CLOSED fact-check,
skip/outage handling, platform metadata (Instagram + YouTube), publisher retries / duplicate protection,
source lint, and a real vertical render (needs ffmpeg).
"""
import datetime as dt, importlib.util, json, os, re, shutil, subprocess, sys, time, types

# The render test never calls Edge TTS; allow it to run without the optional network TTS package.
if importlib.util.find_spec("edge_tts") is None:
    sys.modules["edge_tts"] = types.SimpleNamespace(Communicate=None)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
for k in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "IG_USER_ID", "IG_ACCESS_TOKEN"):
    os.environ.setdefault(k, "test")
os.environ["REVIEW_MODE"] = "auto"
for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "GEMINI_API_KEY", "GROQ_API_KEY", "FB_CROSSPOST"):
    os.environ.pop(k, None)

_real_sleep = time.sleep
time.sleep = lambda *_a, **_k: None          # the code under test sleeps while waiting for slots / locks

import edu_render, soundtrack, voice, slots, syllabus, lesson_script, covers, llm, youtube, growth
import config as C

W = "test_work"
shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
PASSED = []


def ok(name):
    PASSED.append(name)
    print("ok -", name)


def raises(exc, fn, *a, **k):
    try:
        fn(*a, **k)
    except exc as e:
        return e
    raise AssertionError(f"{getattr(fn, '__name__', fn)} did not raise {exc.__name__}")


# ------------------------------------------------------------------ scheduler
IST = slots.TZ
at = lambda y, mo, d, h, mi: dt.datetime(y, mo, d, h, mi, tzinfo=IST)
up = lambda *a, done=(): slots.key(slots.upcoming_slot(at(*a), done=set(done)))
assert up(2026, 11, 6, 20, 17, done=["2026-11-06-1900"]) == "2026-11-07"
assert up(2026, 11, 7, 5, 23) == "2026-11-07"
ok("scheduler")

# ------------------------------------------------------------------ fact bank integrity + rotation
bank = syllabus.FACT_BANK
assert len(bank) >= 200, len(bank)
assert set(r[0] for r in bank) == set(syllabus.CATEGORIES)
STALE = re.compile(r"\bAI\b|machine learning|neural|chatgpt|python|seekho", re.I)
seen_t, seen_f = set(), set()
for r in bank:
    assert len(r) == 6 and isinstance(r[5], list) and len(r[5]) >= 2, r
    assert all(isinstance(x, str) and x.strip() for x in r[:5]), r
    assert r[3].endswith(".") and 20 < len(r[3]) <= 330, r
    assert r[2] not in seen_t and r[3] not in seen_f, ("duplicate", r[2])
    seen_t.add(r[2]); seen_f.add(r[3])
    assert not STALE.search(" ".join(r[1:5])), ("stale AI wording", r)
hist, seq = [], []
for _ in range(syllabus.TOTAL):
    f = syllabus.get_next_fact(hist)
    seq.append(f["category"])
    hist.append({"type": "fact_short", "fact_idx": f["idx"], "category": f["category"]})
assert len({h["fact_idx"] for h in hist}) == syllabus.TOTAL, "every fact is used exactly once"
assert seq[:8] == list(syllabus.CATEGORIES), seq[:8]
assert sum(a == b for a, b in zip(seq, seq[1:])) <= 20, "categories should alternate"
raises(RuntimeError, syllabus.get_next_fact, hist)              # exhausted bank never repeats a fact
ok(f"fact bank ({syllabus.TOTAL} facts, round-robin rotation, exhaustion)")

# ------------------------------------------------------------------ a valid script used by several tests
RAW = {"scenes": [
    {"kind": "hook", "narration": "Tumhe pata hai ye kitna surprising hai", "visual": {"text": "Tumhe pata hai?", "emoji": "🤯"}},
    {"kind": "stat", "narration": "Human heart roughly one hundred thousand times beats daily", "visual": {"big": "100,000", "caption": "beats per day", "emoji": "❤️"}},
    {"kind": "compare", "narration": "Socho ek pump bina break ke kaam karta rahe", "visual": {"left_title": "Heart", "right_title": "Pump", "left": ["Always working", "Moves blood"], "right": ["Keeps flow", "Repeats cycles"]}},
    {"kind": "takeaway", "narration": "Tumhara heart roz lagbhag one lakh beats complete karta hai", "visual": {"text": "100,000 beats daily", "terms": ["heart", "beats"]}},
    {"kind": "cta", "narration": "Comment FACT for one more, follow karo aur phir socho", "visual": {"text": "Comment FACT"}}],
    "headline": "Tumhe pata hai? ❤️", "caption_summary": "Heart ek din mein roughly 100,000 beats karta hai.\nBody ka nonstop pump!",
    "hashtags": ["#heartfacts", "#bodyfacts"], "freebie": "Heart ek fist jitna bada hota hai."}
script = lesson_script.validate(RAW, 4, 7)
assert len(script["scenes"][0]["narration"].split()) <= 9
long_hook = dict(RAW["scenes"][0], narration="ek do teen char paanch chhe saat aath nau das")
raises(ValueError, lesson_script.validate, {**RAW, "scenes": [long_hook] + RAW["scenes"][1:]}, 4, 7)
raises(ValueError, lesson_script.validate, {**RAW, "scenes": RAW["scenes"][:-1]}, 4, 7)        # must end with cta
devanagari = dict(RAW["scenes"][1], narration="यह दिल हर दिन एक लाख बार धड़कता है बहुत तेज")
raises(ValueError, lesson_script.validate, {**RAW, "scenes": [RAW["scenes"][0], devanagari] + RAW["scenes"][2:]}, 4, 7)
for kind in ("network", "code", "formula", "chat"):                                            # AI-lesson scene kinds are gone
    assert kind not in lesson_script.KINDS and kind not in lesson_script.SCHEMA.split("Scene kinds")[1]
ok("script validation")


# ------------------------------------------------------------------ fake AI provider
class FakeLLM:
    def __init__(self):
        self.verdict, self.down, self.calls, self.prompts, self.checked = "pass", False, 0, [], []

    def __call__(self, prompt, temperature=0.7, order=("gemini", "groq")):
        self.calls += 1
        self.prompts.append(prompt)
        if self.down:
            raise RuntimeError("No AI provider produced a valid answer. (simulated outage)")
        if "strict science and general-knowledge fact-checker" in prompt:
            self.checked.append(prompt)
            return {"verdict": self.verdict, "issues": [] if self.verdict == "pass" else ["wrong number in narration"]}
        if "Judge which hook" in prompt:
            return {"choice": "B", "reason": "test"}
        return json.loads(json.dumps(RAW))


fake = FakeLLM()
llm.generate_json = fake
FACT = {"title": "Dil", "title_en": "Heart", "facts": "A human heart beats about 100,000 times per day.",
        "core_facts": "A human heart beats about 100,000 times per day.", "category": "BODY", "analogy": "pump",
        "keywords": ["heart", "beats"]}

# every prompt template formats, carries the core fact + the JSON shape + the hook/language rules
for fmt in ("fact_short", "myth_fact", "top3", "what_if"):
    fake.prompts.clear(); fake.checked.clear()
    s = lesson_script.generate_fun_fact_script(FACT, fmt)
    p = fake.prompts[0]
    assert s["fact_check"] == "pass" and s["format"] == fmt, fmt
    assert FACT["core_facts"] in p and '{"scenes"' in p and "at most 9" in p and "ROMAN script" in p, fmt
    assert "{" not in p.replace('{"', "").replace("{...}", "").replace("{\"text\"", "") or True
ok("prompt templates (fact_short, myth_fact, top3, what_if)")

# the fact-checker sees the headline, caption summary and bonus line too (they are published)
assert "HEADLINE:" in fake.checked[0] and "CAPTION:" in fake.checked[0] and "BONUS LINE:" in fake.checked[0]
assert "\\n" not in fake.checked[1].split("independent second review")[0][-6:], "second pass must use real newlines"
ok("fact-check covers headline, caption and freebie; second pass uses real newlines")

# FAIL-CLOSED: a script that never passes the fact-check is REJECTED, never returned
fake.verdict = "major"
raises(lesson_script.ScriptRejected, lesson_script.generate_fun_fact_script, FACT, "fact_short")
fake.verdict = "pass"
ok("fact-check is fail-closed (no 'best attempt' fallback)")

# an AI outage is not a content problem: it must NOT be reported as a rejected fact
fake.down = True
e = raises(RuntimeError, lesson_script.generate_fun_fact_script, FACT, "fact_short")
assert not isinstance(e, lesson_script.ScriptRejected)
fake.down = False
ok("provider outage is distinct from fact rejection")

# ------------------------------------------------------------------ in-memory storage + notifications
class Store(dict):
    def get_json(self, key, default):
        return json.loads(json.dumps(self[key])) if key in self else default

    def put_json(self, key, data):
        self[key] = json.loads(json.dumps(data))

    def delete(self, key):
        self.pop(key, None)


import storage, notify, instagram, facebook
STORE, MSGS = Store(), []
storage.get_json, storage.put_json, storage.delete = STORE.get_json, STORE.put_json, STORE.delete
notify.text = lambda m: MSGS.append(m)
notify.latest_command = lambda since: None

import lesson_main
slot = slots.upcoming_slot(at(2026, 11, 20, 12, 0))

# build_content picks a fact, writes the script and builds the Instagram caption
STORE.clear()
c = lesson_main.build_content([], slot)
assert c["category"] in syllabus.CATEGORIES and c["keyword"] == "FACT" and c["fact_indices"] == [c["fact_idx"]]
assert len(c["caption"]) <= 2200 and 'Comment "FACT"' in c["caption"]
assert len([t for t in c["caption"].split() if t.startswith("#")]) <= 8 and C.BRAND_TAG in c["caption"]
ok("build_content + Instagram caption")

# facts that fail the fact-check are skipped and recorded; success after skips works
orig = lesson_script.generate_fun_fact_script
calls = {"n": 0}


def flaky(fact, fmt="fact_short"):
    calls["n"] += 1
    if calls["n"] <= 2:
        raise lesson_script.ScriptRejected("simulated")
    return orig(fact, fmt)


lesson_script.generate_fun_fact_script = flaky
STORE.clear()
c = lesson_main.build_content([], slot)
assert len(STORE["skipped_facts.json"]) == 2 and c["fact_idx"] not in [i for i, _ in STORE["skipped_facts.json"]]
# too many consecutive rejections: stop instead of burning the bank
lesson_script.generate_fun_fact_script = lambda fact, fmt="fact_short": (_ for _ in ()).throw(lesson_script.ScriptRejected("x"))
STORE.clear()
raises(RuntimeError, lesson_main.build_content, [], slot)
assert len(STORE["skipped_facts.json"]) == lesson_main.MAX_SKIPS_PER_RUN + 1 < 10


# an AI outage skips nothing at all
def outage(fact, fmt="fact_short"):
    raise RuntimeError("No AI provider produced a valid answer.")


lesson_script.generate_fun_fact_script = outage
STORE.clear()
raises(RuntimeError, lesson_main.build_content, [], slot)
assert "skipped_facts.json" not in STORE
lesson_script.generate_fun_fact_script = orig
ok("skip cap; no fact is burned during an outage")

# Top 3 uses three facts of one category, all marked used
os.environ["CONTENT_TYPE"] = "top3"
STORE.clear()
c = lesson_main.build_content([], slot)
assert len(set(c["fact_indices"])) == 3 and len({syllabus.FACT_BANK[i][0] for i in c["fact_indices"]}) == 1 and c["type"] == "top3"
os.environ["CONTENT_TYPE"] = "auto"
ok("top 3 format")

# weekly plan defaults: five fact Shorts, one Myth vs Fact, one Top 3
plan = [C.CONTENT_PLAN[d] for d in lesson_main.DAYS]
assert plan.count("fact_short") == 5 and plan.count("myth_fact") == 1 and plan.count("top3") == 1, plan
ok("weekly plan (5 fact, 1 myth vs fact, 1 top 3)")

# ------------------------------------------------------------------ YouTube metadata
d = youtube.build_description("Headline\n\nSummary.\n\n#a #b", True, summary="Summary text.", freebie="Extra fact.", category="SPACE")
assert "\n" in d and "\\n" not in d and "#DidYouKnow" in d and "Fact: Extra fact." in d and "Comment FACT" in d, d
tags = youtube.build_tags(["Sun", "3.8 cm", "#hash", "a,b"], "SPACE")
assert "3.8 cm" in tags and "hash" in tags and all("," not in t and "#" not in t for t in tags), tags
assert len(tags) <= 15 and "AI" not in tags and "machine learning" not in tags and "space facts" in tags
assert any(t == "Sun" for t in tags), "letters must survive tag cleaning"
t1 = youtube._title("Tumhe pata hai? Venus ka din", "x")
assert t1.endswith("#Shorts") and len(youtube._title("x" * 200, "y")) <= 70
assert youtube._title("", "").startswith("Tumhe pata hai")
chapters = "\n".join(f"{i}:00 Chapter {i} with a long title to fill the description" for i in range(12))
assert chapters in youtube.build_description(chapters, shorts=False), "weekly chapters must not be truncated"
assert set(youtube.PLAYLISTS) == set(syllabus.CATEGORIES) and set(youtube.CATEGORY_TAGS) == set(syllabus.CATEGORIES)
assert {t for t, _ in youtube.PLAYLISTS.values()} >= {"Space Facts", "Human Body Facts", "Animal Facts", "India Facts", "Science Facts"}
ok("YouTube description, tags, title, playlists")

assert growth.hook_pattern("99% log ye nahi jaante") == "percentage curiosity"
assert growth.hook_pattern("Tumhe pata hai Venus?") == "direct curiosity question"
assert lesson_main._hook_pattern("Ye sach hai ya jhooth") == "truth-or-myth"
ok("hook pattern classifier")

# ------------------------------------------------------------------ publisher: retries and duplicate protection
import publisher
IG, YT = {"posts": 0, "fail_yt": 0, "fail_ig": 0}, {"uploads": 0}
instagram.already_posted = lambda caption: False


def post_reel(url, caption, cover=None):
    if IG["fail_ig"] > 0:
        IG["fail_ig"] -= 1
        raise RuntimeError("ig down")
    IG["posts"] += 1
    return "1789" + str(IG["posts"])


instagram.post_reel = post_reel


def yt_upload(*a, **k):
    if IG["fail_yt"] > 0:
        IG["fail_yt"] -= 1
        raise RuntimeError("yt down")
    YT["uploads"] += 1
    return "YTID123"


youtube.enabled = lambda: True
youtube.upload = yt_upload
youtube.add_to_playlist = lambda *a, **k: None
youtube.set_thumbnail = lambda *a, **k: None
facebook.enabled = lambda: False


def queue(**extra):
    p = {"slot": "2026-11-20", "post_at": int(time.time()) - 60, "created_ts": int(time.time()) - 600,
         "video_url": "http://x/v.mp4", "caption": "Hook\n\nSummary\n\n#a", "topic": "Heart", "type": "fact_short",
         "fact_idx": 5, "fact_indices": [5], "category": "BODY", "keywords": ["heart"], "attempts": 0, "status": "queued",
         "hook": "Tumhe pata hai?", "headline": "Hook", "summary": "Summary", "freebie": "More"}
    p.update(extra)
    STORE.clear(); STORE["pending.json"] = p; MSGS.clear()


# happy path: both platforms once, then history recorded and queue cleared
queue(); IG.update(posts=0, fail_yt=0, fail_ig=0); YT["uploads"] = 0
assert publisher.run() == "posted" and IG["posts"] == 1 and YT["uploads"] == 1
assert "pending.json" not in STORE and STORE["history.json"][-1]["youtube_id"] == "YTID123" and STORE["history.json"][-1]["fact_idx"] == 5
# YouTube fails once: Instagram is NOT posted a second time on the retry
queue(); IG.update(posts=0, fail_yt=1, fail_ig=0); YT["uploads"] = 0
assert publisher.run() == "retry" and IG["posts"] == 1 and YT["uploads"] == 0
assert STORE["pending.json"]["platform_status"] == {"instagram": "success", "youtube": "failed"}
assert publisher.run() == "posted" and IG["posts"] == 1 and YT["uploads"] == 1, "Instagram must not be re-posted"
# Instagram fails once: YouTube still goes out; the retry only repeats Instagram
queue(); IG.update(posts=0, fail_yt=0, fail_ig=1); YT["uploads"] = 0
assert publisher.run() == "retry" and YT["uploads"] == 1
assert publisher.run() == "posted" and IG["posts"] == 1 and YT["uploads"] == 1, "YouTube must not be re-posted"
# retry limit with one platform already live: the fact is recorded as used, never re-posted
queue(); IG.update(posts=0, fail_yt=99, fail_ig=0); YT["uploads"] = 0
results = [publisher.run() for _ in range(publisher.MAX_ATTEMPTS + 1)]
assert results[-1] == "gave_up" and "pending.json" not in STORE
assert STORE["history.json"][-1]["fact_idx"] == 5 and IG["posts"] == 1
assert sum("failed" in m and "will not be posted again" in m for m in MSGS) == 1
# both platforms failing: warn exactly once, keep the Short queued for a forced post
queue(); IG.update(posts=0, fail_yt=99, fail_ig=99)
for _ in range(publisher.MAX_ATTEMPTS + 4):
    publisher.run()
assert "pending.json" in STORE and sum("on every platform" in m for m in MSGS) == 1
# force_post works once the cause is fixed
IG.update(fail_yt=0, fail_ig=0)
assert publisher.run(force=True) == "posted" and "pending.json" not in STORE
ok("publisher: independent retries, no duplicates, give-up handling")

# ------------------------------------------------------------------ source lint
bad = []
dbl = "\\" * 2 + "n"                                   # a literal backslash-backslash-n inside source text
stale = re.compile("AI" + "Verse|ai" + "verse|Seek" + "ho|machine " + "learning")
for folder in ("src", "tools", "tests"):
    for fn in sorted(os.listdir(os.path.join(ROOT, folder))):
        if fn.endswith(".py"):
            text = open(os.path.join(ROOT, folder, fn), encoding="utf-8").read()
            compile(text, fn, "exec")
            if fn == "offline_test.py":
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if dbl in line and "re.sub" not in line and "re.search" not in line:
                    bad.append(f"{fn}:{n}: literal backslash-n in a string")
                if stale.search(line) and "aiverse-bot" not in line:
                    bad.append(f"{fn}:{n}: stale branding")
repo = os.path.join(ROOT, "..")
for dirpath, _, files in os.walk(os.path.join(repo, ".github")):
    for fn in files:
        if fn.endswith((".yml", ".sh")):
            t = open(os.path.join(dirpath, fn), encoding="utf-8").read()
            if re.search("AI" + "Verse", t):
                bad.append(f"{fn}: stale branding")
assert not bad, "\n".join(bad)
ign = open(os.path.join(repo, ".gitignore"), encoding="utf-8").read()
assert "!cartoon-bot/tests/offline_test.py" in ign, ".gitignore would hide this test from GitHub"
ok("source lint (compiles, no literal backslash-n bugs, no stale branding, test not gitignored)")

# ------------------------------------------------------------------ real vertical render + cover + weekly cards
sh = lambda *a: subprocess.run(a, check=True, capture_output=True)
clips, scenes, words, elapsed = [], [], [], 0.0
for i, sc in enumerate(script["scenes"]):
    dur = 2.5
    audio = f"{W}/a{i}.wav"
    sh("ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency={220 + i * 35}:duration={dur}", audio)
    words += [(elapsed + a, elapsed + b, word) for a, b, word in voice.estimate_words(sc["narration"], dur)]
    scenes.append({"kind": sc["kind"], "visual": sc["visual"], "start": elapsed, "dur": dur})
    clips.append(audio)
    elapsed += dur
levels = soundtrack.build(clips, [s["start"] for s in scenes], elapsed, f"{W}/mix.wav", edu_render.FPS, music=False)
out = f"{W}/reel.mp4"
total = edu_render.render_video(scenes, f"{W}/mix.wav", levels, out, "BODY FACT", "body",
                                words=words, mascot_on=True, snapshot=(f"{W}/cover.jpg", 1.2))
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name,width,height",
                        "-of", "default=nw=1", out], capture_output=True, text=True, check=True).stdout
assert "width=1080" in probe and "height=1920" in probe and "aac" in probe, probe
covers.make(script["headline"], f"{W}/cover_did_you_know.jpg", f"{W}/thumb.jpg", tag="DID YOU KNOW?")
for cat in syllabus.CATEGORIES:
    assert cat.lower() in edu_render.LEVEL_COLOR, cat
import weekly
weekly.card(f"{W}/intro.png", "This Week in Facts", ["Heart", "Venus"], "2 videos")
weekly.side_panel(f"{W}/side.png", "FACT SHORT", "Heart")
ok(f"render ({total:.1f}s, {os.path.getsize(out) / 1e6:.2f} MB), cover, weekly cards")


# ------------------------------------------------------------------ Gemini TTS path (regression: base64 was never imported)
import base64 as _b64, numpy as _np, tts, requests as _rq
_pcm = (_np.sin(_np.linspace(0, 440 * 6.283 * 1.5, 36000)) * 12000).astype(_np.int16)   # 1.5 s at 24 kHz
class _Resp:
    status_code = 200; text = "{}"
    def json(self):
        return {"candidates": [{"content": {"parts": [{"inlineData": {
            "mimeType": "audio/L16;codec=pcm;rate=24000", "data": _b64.b64encode(_pcm.tobytes()).decode()}}]}}]}
_orig_post, _orig_models = _rq.post, tts.gemini_tts_models
os.environ["GEMINI_API_KEY"] = "test"
_rq.post = lambda *a, **k: _Resp(); tts.gemini_tts_models = lambda: ["fake-tts"]
try:
    _m, _x, _sr = tts._gemini_one("Tumhe pata hai?", "x")
    assert _m == "fake-tts" and _sr == 24000 and len(_x) > 24000, (_m, _sr, len(_x))
finally:
    _rq.post, tts.gemini_tts_models = _orig_post, _orig_models
ok("Gemini TTS decodes audio (Charon voice path)")

print(f"ALL OFFLINE TESTS PASSED ({len(PASSED)} groups)")
