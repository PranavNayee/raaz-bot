import os, re

# Automatically load .env if present (local development convenience)
_env_path = os.path.join(os.path.dirname(__file__), "..", "..", ".env")
if os.path.exists(_env_path):
    try:
        with open(_env_path) as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    _k, _v = _k.strip(), _v.strip().strip("'\"")
                    if _k and _k not in os.environ:
                        os.environ[_k] = _v
    except Exception:
        pass

def env(name, default=None, required=False):
    v = os.environ.get(name, default)
    if required and not v:
        raise RuntimeError(f"Missing secret/env var: {name}")
    return v

def flag(name, default="true"):
    return str(env(name, default) or default).strip().lower() in ("1", "true", "yes", "on")

# ---------------- Secrets (GitHub: Settings > Secrets and variables > Actions) ----------------
GEMINI_API_KEY   = lambda: env("GEMINI_API_KEY", required=True)
TELEGRAM_TOKEN   = lambda: env("TELEGRAM_BOT_TOKEN", required=True)
TELEGRAM_CHAT_ID = lambda: str(env("TELEGRAM_CHAT_ID", required=True))
SUPABASE_URL     = lambda: env("SUPABASE_URL", required=True).rstrip("/")      # https://xxxx.supabase.co
SUPABASE_KEY     = lambda: env("SUPABASE_SERVICE_KEY", required=True)         # secret / service_role key
SUPABASE_BUCKET  = lambda: env("SUPABASE_BUCKET", "cartoon-reels")            # must be a PUBLIC bucket
IG_USER_ID       = lambda: env("IG_USER_ID", required=True)
IG_ACCESS_TOKEN  = lambda: env("IG_ACCESS_TOKEN", required=True)

# ---------------- Behaviour (GitHub: Settings > Secrets and variables > Actions > Variables) ----------------
# REVIEW_MODE: auto             -> posts by itself at the slot time
#              auto_unless_skip -> posts at the slot unless you send /skip in Telegram
#              approve          -> posts at/after the slot only once you send /post in Telegram
REVIEW_MODE  = (env("REVIEW_MODE", "approve") or "approve").strip().lower()
REVIEW_HOURS = float(env("REVIEW_HOURS", "2"))   # auto_unless_skip: minimum time you get to /skip after the preview

# ---------------- Schedule ----------------
POST_TIME          = env("POST_TIME", "08:00") or "08:00"           # first daily posting time (24h, in TIMEZONE)
# Daily posting slots; default is one Short per day. Add a second slot with POST_TIMES if desired.
POST_TIMES = [t.strip() for t in (env("POST_TIMES", "") or f"{POST_TIME}").split(",") if t.strip()]
TIMEZONE           = env("TIMEZONE", "Asia/Kolkata") or "Asia/Kolkata"
LATE_GRACE_MINUTES = int(env("LATE_GRACE_MINUTES", "180") or 180)   # a late reel still posts up to 3 h after its slot
MAX_WAIT_MINUTES   = int(env("MAX_WAIT_MINUTES", "330") or 330)     # a job may sleep this long to hit the slot exactly

# ---------------- 2D animation ----------------
MASCOT = flag("MASCOT")      # animated curious fact mascot: blinks, gestures, lip-syncs to the voice
MUSIC  = flag("MUSIC")       # soft background music bed (generated, or a file from assets/music), ducked under voice
MUSIC_DIR = os.path.join(os.path.dirname(__file__), "..", "assets", "music")

# ---------------- Weekly content plan ----------------
# Weekly fact formats: five fact Shorts, one Myth vs Fact, one Top 3.
CONTENT_PLAN = dict(x.split(":") for x in (env("CONTENT_PLAN", "") or
                    "mon:fact_short,tue:fact_short,wed:fact_short,thu:fact_short,fri:fact_short,sat:myth_fact,sun:top3").split(","))
# second daily slot (only used when POST_TIMES lists two times)
CONTENT_PLAN_PM = dict(x.split(":") for x in (env("CONTENT_PLAN_PM", "") or
                    "mon:fact_short,tue:fact_short,wed:fact_short,thu:fact_short,fri:fact_short,sat:myth_fact,sun:top3").split(","))

# ---------------- The series & channel (edit freely) ----------------
SERIES_NAME = env("SERIES_NAME", "TumhePataHai") or "TumhePataHai"
LINKS_URL = env("LINKS_URL", "https://pranavnayee.github.io/aiverse-bot/links.html") or ""   # free link-in-bio page (edit docs/links.html)
BRAND_TAG = "#" + re.sub(r"[^a-z0-9]", "", SERIES_NAME.lower())

# Content language: "hinglish" (default), "english_only", "hindi_only"
LANGUAGE_MODE = env("LANGUAGE_MODE", "hinglish")

# Trending news ratio: how often to use fresh trending news vs curated fact bank
# 0.0 = always fact bank (old behaviour), 0.4 = 40% trending (recommended), 1.0 = always news
NEWS_RATIO = float(env("NEWS_RATIO", "0.4") or "0.4")

# ---------------- Voice ----------------
# Christopher voice: Deep, crisp male voice with clear authoritative cadence for Hinglish & English
VOICE_NAME  = env("VOICE_NAME", "en-US-ChristopherNeural") or "en-US-ChristopherNeural"
VOICE_RATE  = env("VOICE_RATE", "-3%") or "-3%"          # optimal pacing: articulate, energetic
VOICE_PITCH = env("VOICE_PITCH", "-5Hz") or "-5Hz"       # deep, commanding radio-presence
VOICE_FX    = flag("VOICE_FX", "true")                   # broadcast polish: bass, clarity, compression

VOICES = {
    "hinglish":       {"voice": VOICE_NAME,            "rate": VOICE_RATE, "pitch": VOICE_PITCH},  # Christopher - main narrator
    "hinglish_roman": {"voice": VOICE_NAME,            "rate": VOICE_RATE, "pitch": VOICE_PITCH},  # Christopher handles Roman well
    "english":        {"voice": VOICE_NAME,            "rate": VOICE_RATE, "pitch": VOICE_PITCH},  # Christopher for English
    "narrator":       {"voice": VOICE_NAME,            "rate": VOICE_RATE, "pitch": VOICE_PITCH},
    "hindi":          {"voice": VOICE_NAME,            "rate": VOICE_RATE, "pitch": VOICE_PITCH},
}

# deep, powerful "radio" voice chain (ffmpeg filters)
VOICE_FILTER = ("highpass=f=70,equalizer=f=110:t=q:w=1:g=5,equalizer=f=320:t=q:w=1.2:g=-2,"
                "equalizer=f=3200:t=q:w=1.5:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=5:release=90:makeup=3,"
                "alimiter=limit=0.95")

def get_lesson_voice():
    if LANGUAGE_MODE == "english_only":
        return "english"
    if LANGUAGE_MODE == "hindi_only":
        return "hindi"
    return "hinglish"

DEFAULT_LESSON_VOICE = get_lesson_voice()
SPEAK_DEVANAGARI = LANGUAGE_MODE == "hinglish" and VOICE_NAME.startswith("hi-")   # edge fallback only

# ---------------- Human-like voice providers (see tts.py) ----------------
# gemini = Gemini TTS (natural, expressive voices - recommended!)
# edge = Microsoft Edge TTS (fallback)
# auto = Try Gemini first, then Edge
TTS_PROVIDER     = (env("TTS_PROVIDER", "gemini") or "gemini").strip().lower()
GEMINI_VOICE     = env("GEMINI_VOICE", "Charon") or "Charon"          # Charon (deep male) / Orus / Fenrir / Aoede / Kore / Puck / Iapetus
GEMINI_SPEAK_DEVANAGARI = flag("GEMINI_SPEAK_DEVANAGARI", "false")   # Hinglish: read Roman text (false) or Devanagari copy
# Gemini voices need light polish; the Edge voice can use the heavier chain.
VOICE_FILTER_LIGHT = "highpass=f=60,acompressor=threshold=-18dB:ratio=2:attack=8:release=120:makeup=2,alimiter=limit=0.95"
