"""Writes Hinglish fact Short scripts as structured scenes (what to SAY + what to SHOW), then has two independent
AI passes fact-check them. FAIL-CLOSED: a script that does not pass the fact-check is never returned and never posted.
  * ScriptRejected  -> the fact/script was bad; the caller skips that fact.
  * RuntimeError    -> the AI providers were down; the caller must NOT skip or burn the fact."""
import re
import llm
import config as C
from util import log


class ScriptRejected(Exception):
    """The script could not be made correct (format or fact-check) after all attempts."""


SCHEMA = """Return ONLY one JSON object with exactly this shape:
{"scenes": [{"kind": "...", "narration": "what is SPOKEN (Roman script)", "visual": {...}}, ...],
 "headline": "scroll-stopping title, max 70 chars, may end with one emoji",
 "caption_summary": "two short lines (use a newline between them) restating ONLY the core fact",
 "hashtags": ["5 to 8 niche hashtags"], "freebie": "one short line restating the SAME core fact differently", "key_terms": ["up to 3 terms"]}

Scene kinds and their "visual" fields (keep texts SHORT, they appear big on a phone screen):
- hook:     {"text": "question/surprise, max 9 words", "emoji": "one emoji"}
- bullets:  {"heading": "max 4 words", "items": ["max 6 words each", 2 to 4 items]}
- flow:     {"heading": "max 4 words", "steps": [{"label": "max 3 words", "emoji": "one emoji"}, 2 to 5 steps], "caption": "optional, max 8 words"}
- compare:  {"left_title": "max 3 words", "right_title": "max 3 words", "left": ["max 4 words", 2 to 3 items], "right": ["max 4 words", 2 to 3 items]}
- stat:     {"big": "the key number or term, max 10 chars", "caption": "max 8 words", "emoji": "one emoji"}
- takeaway: {"text": "one-line mind-blown summary, max 14 words", "terms": ["max 3 words", up to 3 key terms]}
- cta:      {"text": "teaser, max 10 words"}
Use at least 3 different kinds. First scene is kind hook, last scene is kind cta. Never put two scenes of the same kind in a row."""

HOOK_RULE = """First spoken line: maximum 9 words, no greeting or channel name. Create a curiosity gap and stop the scroll.
Use VIRAL patterns such as "99% log ye nahi jaante", "Tumhe pata hai", "Ye sunke dimaag hil jayega",
"Ye sach hai ya jhooth?", "Sirf 1% log jaante hain", "Ye fact sunke hosh ud jayenge",
"Koi nahi batata ye baat", "Ye possible hai kya?!", "NASA ne ye kiya confirm",
"Scientists ne dhundha kuch aisa", "India ne ye record toda!", "Ye dekh ke yakeen nahi hoga"."""

_COMMON = """{feedback}{winners}
LANGUAGE: {language_instruction}
FACTUAL SAFETY: narration, on-screen text, headline, caption_summary and freebie may state ONLY what the reference fact(s) say. Do not add any number, date, name, comparison, cause, record or claim that is not explicitly contained in it. The everyday analogy is illustration only and must not introduce new facts.
HOOK: first spoken line at most 9 words, no greeting or channel name, curiosity gap (patterns: "99% log ye nahi jaante", "Tumhe pata hai", "Ye sunke dimaag hil jayega", "Ye sach hai ya jhooth", "Sirf 1% log jaante hain", "Ye fact sunke hosh ud jayenge", "Scientists ne dhundha kuch aisa"). The last spoken line (CTA) must flow back into the hook so the Short loops, and must ask viewers to comment "FACT" for one more fact, follow the channel, and save the video.
VIRAL OPTIMIZATION: Make the hook so shocking/curious that the viewer CANNOT scroll past. The first 2 seconds decide everything. Use dramatic pauses and confident delivery cues. End with a loop-back that makes the viewer watch again.
{schema}
"""

FACT_SHORT_PROMPT = """Create a 20-30 second animated DID YOU KNOW fact Short for the channel {channel}.
FORMAT: FACT SHORT. Hook -> 2-3 story/explain scenes -> mind-blown line -> CTA. 5 scenes, about 65-95 spoken words in total.
CATEGORY: {category}
TOPIC: {title}
SINGLE CORE FACT (the ONLY factual claim allowed): {facts}
INDIAN EVERYDAY ANALOGY (illustration only): {analogy}
KEYWORDS: {keywords}
""" + _COMMON

MYTH_FACT_PROMPT = """Create a 15-25 second MYTH vs FACT Short for the channel {channel}.
FORMAT: hook -> the common belief -> the verified fact -> takeaway -> CTA. 4-5 scenes, about 50-80 spoken words.
CATEGORY: {category}
TOPIC: {title}
ONLY VERIFIED CORE FACT: {facts}
Use "Sab log sochte hain X... par sach ye hai." ONLY if the core fact itself shows that X is wrong; otherwise frame it as a question ("Ye sach hai ya jhooth?"). Never invent the myth's details.
""" + _COMMON

TOP_LIST_PROMPT = """Create a 25-35 second TOP 3 fact Short for the channel {channel}.
FORMAT: hook -> three list scenes (one per reference fact, in the given order) -> mind-blown payoff -> CTA. 5-7 scenes, about 80-110 spoken words.
CATEGORY: {category}
TOPIC: {title}
REFERENCE FACTS (separated by |; the only source of truth; use each exactly once): {facts}
Do not invent rankings, superlatives or extra numbers.
""" + _COMMON

WHAT_IF_PROMPT = """Create a 25-35 second "Kya hoga agar...?" fact Short for the channel {channel}.
FORMAT: hook -> 2-3 explanation scenes -> mind-blown line -> CTA. 5-7 scenes, about 80-110 spoken words.
CATEGORY: {category}
TOPIC: {title}
CORE FACT (only allowed factual source): {facts}
Any imagined outcome must be clearly labelled as imagination ("socho agar..."), never stated as fact.
""" + _COMMON

FACT_PROMPT = """You are a strict science and general-knowledge fact-checker.
REFERENCE CORE FACT (single source of truth): {facts}
TOPIC: {title_en}
SCRIPT (narration, on-screen text, caption and bonus line):
{script}
Reject wrong numbers, outdated records, disputed claims, anything unverifiable, and every claim not directly supported by the reference core fact. Check narration, visual labels, headline, caption, bonus line, analogy wording, dates, names and units. Do not accept "studies say" or unsupported context.
Verdict: "pass" = every factual statement is supported; "minor" = style-only issue with no factual risk; "major" = any unsupported, wrong, disputed or unverifiable claim.
Return ONLY JSON: {{"verdict": "pass|minor|major", "issues": ["specific issue"]}}"""

KINDS = {"hook", "bullets", "flow", "compare", "stat", "takeaway", "image", "cta"}

def _s(x, n):
    return re.sub(r"\s+", " ", str(x or "")).strip()[:n]

def _list(x, lo, hi, n):
    items = [_s(i, n) for i in (x or []) if _s(i, n)]
    if len(items) < lo:
        raise ValueError(f"needs {lo}-{hi} items")
    return items[:hi]

def _roman_ratio(text):
    letters = [c for c in text if c.isalpha()]
    return sum(c.isascii() for c in letters) / len(letters) if letters else 0

def clean_scene(i, sc):
    """Validate and trim one scene; raises ValueError with a message the writer can learn from."""
    kind = sc.get("kind")
    if kind not in KINDS:
        raise ValueError(f"scene {i}: unknown kind '{kind}'")
    nar = _s(sc.get("narration"), 400)
    words = len(nar.split())
    if not (3 <= words <= 38):
        raise ValueError(f"scene {i}: narration has {words} words (need 3-38)")
    if C.LANGUAGE_MODE != "hindi_only" and _roman_ratio(nar) < 0.9:
        raise ValueError(f"scene {i}: narration must be in Roman script, no Devanagari")
    v = sc.get("visual") or {}
    try:
        if kind == "hook":
            vis = {"text": _s(v.get("text"), 70), "emoji": _s(v.get("emoji"), 4)}
            assert vis["text"]
        elif kind == "bullets":
            vis = {"heading": _s(v.get("heading"), 34), "items": _list(v.get("items"), 2, 4, 44)}
        elif kind == "flow":
            steps = [{"label": _s(s.get("label"), 26), "emoji": _s(s.get("emoji"), 4)} for s in (v.get("steps") or []) if isinstance(s, dict) and _s(s.get("label"), 26)]
            assert 2 <= len(steps) <= 5
            vis = {"heading": _s(v.get("heading"), 34), "steps": steps[:5], "caption": _s(v.get("caption"), 60)}
        elif kind == "compare":
            vis = {"left_title": _s(v.get("left_title"), 22), "right_title": _s(v.get("right_title"), 22),
                   "left": _list(v.get("left"), 2, 3, 34), "right": _list(v.get("right"), 2, 3, 34)}
        elif kind == "stat":
            vis = {"big": _s(v.get("big"), 12), "caption": _s(v.get("caption"), 60), "emoji": _s(v.get("emoji"), 4)}
            assert vis["big"]
        elif kind == "takeaway":
            vis = {"text": _s(v.get("text"), 100), "terms": _list(v.get("terms"), 1, 3, 24)}
            assert vis["text"]
        elif kind == "image":
            vis = {"prompt": _s(v.get("prompt"), 500), "caption": _s(v.get("caption"), 40)}
            assert len(vis["prompt"]) > 15
        else:  # cta
            vis = {"text": _s(v.get("text"), 80) or "Comment FACT for one more"}
    except (AssertionError, ValueError, TypeError) as e:
        raise ValueError(f"scene {i} ({kind}): visual fields invalid or missing ({e})")
    return {"kind": kind, "narration": nar, "visual": vis}

def validate(raw, min_scenes=5, max_scenes=10):
    if not isinstance(raw, dict) or not isinstance(raw.get("scenes"), list):
        raise ValueError("answer must be a JSON object with a 'scenes' list")
    scenes = [clean_scene(i + 1, s) for i, s in enumerate(raw["scenes"]) if isinstance(s, dict)]
    if not (min_scenes <= len(scenes) <= max_scenes):
        raise ValueError(f"need {min_scenes}-{max_scenes} scenes, got {len(scenes)}")
    if scenes[0]["kind"] not in ("hook", "image") or scenes[-1]["kind"] != "cta":
        raise ValueError("first scene must be kind=hook (or kind=image showing the result) and last scene kind=cta")
    if len(scenes[0]["narration"].split()) > 9:
        raise ValueError("hook must be at most 9 spoken words")
    if len({s["kind"] for s in scenes}) < 3:
        raise ValueError("use at least 3 different visual kinds")
    total = sum(len(s["narration"].split()) for s in scenes)
    if not (40 <= total <= 150):
        raise ValueError(f"total narration is {total} words (need about 65-100, keep it short)")
    terms = [_s(t, 28) for t in (raw.get("key_terms") or []) if _s(t, 28)][:3]
    tags = [("#" + re.sub(r"[^\w]", "", str(t)).lower()) for t in (raw.get("hashtags") or []) if re.sub(r"[^\w]", "", str(t))][:5]
    return {"scenes": scenes, "caption_summary": _s(raw.get("caption_summary"), 260), "key_terms": terms,
            "headline": _s(raw.get("headline"), 90), "hashtags": tags,
            "freebie": re.sub(r"[ \t]+", " ", str(raw.get("freebie") or "")).strip()[:900]}

def _script_text(script):
    scenes = "\n".join(f"[{s['kind']}] SAY: {s['narration']} | SHOW: {s['visual']}" for s in script["scenes"])
    extra = (f"\nHEADLINE: {script.get('headline', '')}\nCAPTION: {script.get('caption_summary', '')}"
             f"\nBONUS LINE: {script.get('freebie', '')}")
    return scenes + extra

def fact_check(script, facts, title_en):
    """Two independent passes (provider order reversed) + a visual-flow check. Any non-pass/minor verdict is 'major'."""
    prompt = FACT_PROMPT.format(facts=facts, title_en=title_en, script=_script_text(script))
    first = llm.generate_json(prompt, temperature=0, order=("groq", "gemini"))
    verdicts = [str(first.get("verdict", "major")).lower()]
    issues = [str(i)[:200] for i in (first.get("issues") or [])][:5]

    # Independent second pass. With only one API key it may use the same provider; a missing verdict counts as 'major'.
    second = llm.generate_json(
        prompt + "\n\nThis is an independent second review. Re-check every spoken and visible claim.",
        temperature=0, order=("gemini", "groq"))
    verdicts.append(str(second.get("verdict", "major")).lower())
    issues.extend(str(i)[:200] for i in (second.get("issues") or [])[:5])

    if any(v not in ("pass", "minor") for v in verdicts):
        return "major", issues[:8]
    verdict = "minor" if "minor" in verdicts else "pass"
    flow = _check_visual_consistency(script)
    if flow != "pass":
        verdict = "minor"
        issues.append(f"Visual flow: {flow}")
    return verdict, issues[:8]


def _check_visual_consistency(script):
    """Cosmetic scene-flow check (never a factual reject)."""
    kinds = [s["kind"] for s in script["scenes"]]
    for a, b in zip(kinds, kinds[1:]):
        if a == b and a not in ("hook", "cta", "takeaway"):
            return f"consecutive {a} scenes - vary the visuals"
    if kinds[0] in ("stat", "bullets"):
        return "hook should be more engaging than stat/bullets"
    return "pass"

# A 'minor' verdict whose issues describe real factual trouble is treated as a rejection.
_SERIOUS = re.compile(r"incorrect|inaccurate|wrong|invalid|misleading|false|mistake|overstat|exaggerat|overclaim|"
                      r"unsupported|unverif|not (?:in|supported|stated|mentioned)|not directly|disputed|outdated", re.I)
WINNERS = ""     # filled by lesson_main from analytics: hooks that performed best on this channel

def _make(prompt_fn, facts, title_en, min_scenes, max_scenes, attempts=2):
    """Write -> validate -> fact-check, up to `attempts` times. Returns only a script that passed.
    Raises ScriptRejected when the content cannot be made correct; RuntimeError (AI outage) propagates untouched."""
    feedback = ""
    for n in range(1, attempts + 1):
        fb = f"\nYOUR PREVIOUS ATTEMPT WAS REJECTED. Fix exactly this: {feedback}\n" if feedback else ""
        if n == 1:                                       # A/B: two variants, pick the stronger hook
            versions, err = [], None
            for temp in (0.7, 0.85):
                try:
                    versions.append(validate(llm.generate_json(prompt_fn(fb), temperature=temp), min_scenes, max_scenes))
                except ValueError as e:
                    err = e; log(f"  attempt 1 variant rejected (format): {e}")
                except RuntimeError as e:                # providers down: keep variant A if we already have it
                    if not versions:
                        raise
                    log(f"  second A/B variant skipped (AI busy): {str(e)[:120]}")
                    break
            if not versions:
                feedback = str(err); continue
            script = versions[0] if len(versions) == 1 else _select_better_script(versions[0], versions[1], title_en)
        else:
            try:
                script = validate(llm.generate_json(prompt_fn(fb), temperature=0.7), min_scenes, max_scenes)
            except ValueError as e:
                feedback = str(e); log(f"  attempt {n} rejected (format): {e}"); continue

        verdict, issues = fact_check(script, facts, title_en)
        log(f"  attempt {n}: fact-check = {verdict} {issues}")
        if verdict == "minor" and any(_SERIOUS.search(i) for i in issues):
            verdict = "major"
        if verdict in ("pass", "minor"):
            script["fact_check"] = verdict
            return script
        feedback = "factual problems: " + "; ".join(issues or ["unspecified"])

    raise ScriptRejected(f"No script passed the fact-check after {attempts} attempts. Last problem: {feedback}")

def _select_better_script(script_a, script_b, title_en):
    """Ask the AI which hook stops the scroll better; any failure keeps variant A."""
    prompt = f"""Judge which hook is more likely to stop a viewer scrolling.
Topic: {title_en}
A: {script_a['scenes'][0]['narration']}
B: {script_b['scenes'][0]['narration']}
Rank on scroll-stopping curiosity, curiosity gap, clarity and relevance. Prefer 9 words or fewer; no greeting or channel name.
Return ONLY JSON: {{"choice": "A"|"B", "reason": "one sentence"}}"""
    try:
        result = llm.generate_json(prompt, temperature=0)
        choice = str(result.get("choice", "A")).strip().upper()
        log(f"  A/B selection: chose {choice} - {result.get('reason', 'unknown')}")
        return script_b if choice == "B" else script_a
    except Exception:
        log("  A/B selection failed, using script A")
        return script_a

def _language():
    if C.LANGUAGE_MODE == "english_only":
        return "CLEAR ENGLISH", ("Use clear, simple English in a friendly, curious tone, like telling a friend a surprising fact. "
                                 "No emojis or symbols like = * % in 'narration' (it is read aloud).")
    if C.LANGUAGE_MODE == "hindi_only":
        return "PURE HINDI (Devanagari)", ("Pure Hindi in Devanagari script, friendly and conversational. "
                                           "No emojis or symbols in 'narration' (it is read aloud).")
    return "HINGLISH", ("Natural conversational Hinglish in ROMAN script only (no Devanagari): Hindi words like hai, kaise, kyun, matlab, socho; "
                        "science and general terms stay in English. Friendly, like telling a friend a surprising fact. "
                        "No emojis or symbols like = * % in 'narration' (it is read aloud); write numbers the way they are spoken.")

def _winners():
    return f"\nHOOKS THAT PERFORMED BEST ON THIS CHANNEL (learn their style, do not copy): {WINNERS}\n" if WINNERS else ""

SCENE_RANGE = {"fact_short": (4, 6), "myth_fact": (4, 6), "top3": (5, 8), "what_if": (5, 8)}

def generate_fun_fact_script(fact, format_type="fact_short"):
    """Write one checked fact Short script. Raises ScriptRejected (bad content) or RuntimeError (AI outage)."""
    prompts = {"fact_short": FACT_SHORT_PROMPT, "myth_fact": MYTH_FACT_PROMPT,
               "top3": TOP_LIST_PROMPT, "what_if": WHAT_IF_PROMPT}
    format_type = format_type if format_type in prompts else "fact_short"
    template = prompts[format_type]
    facts = fact.get("core_facts", fact["facts"])
    en = C.LANGUAGE_MODE == "english_only"
    def prompt(fb):
        _, instr = _language()
        return template.format(channel=C.SERIES_NAME, title=fact["title_en"] if en else fact["title"],
                               facts=facts, category=fact.get("category", "SCIENCE"),
                               analogy=fact.get("analogy", "") + (" (adapt it into English)" if en else ""),
                               keywords=", ".join(fact.get("keywords", [])), feedback=fb, winners=_winners(),
                               language_instruction=instr, schema=SCHEMA)
    log(f"Writing {format_type}: {fact['title']}")
    lo, hi = SCENE_RANGE[format_type]
    script = _make(prompt, facts, fact.get("title_en", fact["title"]), lo, hi)
    script["format"] = format_type
    return script

SPEECH_PROMPT = """Convert each Hinglish narration line (Roman script) into the form a native HINDI text-to-speech voice reads perfectly.
Rules:
- Write Hindi words in Devanagari (e.g. "samjho" -> "समझो", "kya" -> "क्या", "hai" -> "है").
- Keep English words and science terms in English Latin script exactly (Moon, Venus, DNA, kilometre...).
- Keep the SAME words in the SAME order. Do not add, drop, translate or explain anything.
- Write numbers and symbols the way they should be spoken.
- Keep the punctuation (? ! , .). Use "।" or "." for full stops.

LINES:
{lines}

Return ONLY JSON: {{"speech": ["line 1 converted", "line 2 converted", ...]}} with exactly {n} items."""

_DEV = re.compile(r"[ऀ-ॿ]")

def to_speech(narrations):
    """Roman Hinglish lines -> Devanagari-for-TTS lines (English terms kept). Returns a list with None for any
    line that could not be converted safely (that line is then spoken from the Roman text)."""
    lines = "\n".join(f"{i+1}. {t}" for i, t in enumerate(narrations))
    try:
        res = llm.generate_json(SPEECH_PROMPT.format(lines=lines, n=len(narrations)), temperature=0,
                                order=("groq", "gemini"))
        out = [str(x) for x in (res.get("speech") or [])]
    except Exception as e:
        log(f"  Devanagari conversion failed, speaking Roman text: {e}")
        return [None] * len(narrations)
    if len(out) != len(narrations):
        log(f"  Devanagari conversion returned {len(out)} lines for {len(narrations)}; speaking Roman text")
        return [None] * len(narrations)
    good = []
    for rom, dev in zip(narrations, out):
        dev = re.sub(r"^\s*\d+[.)]\s*", "", dev).strip()
        n_r, n_d = len(rom.split()), len(dev.split())
        ok = bool(_DEV.search(dev)) and 0.6 * n_r <= n_d <= 1.5 * n_r
        good.append(dev if ok else None)
    log(f"  Devanagari speech ready for {sum(g is not None for g in good)}/{len(good)} scenes")
    return good
