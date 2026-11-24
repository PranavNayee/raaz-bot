#!/usr/bin/env python3
"""
Generate one reel locally without posting to any platform.
This is a dry run that creates the video but doesn't upload anywhere.
"""
import os
import sys

# Set up minimal environment variables for local generation
os.environ["DRY_RUN"] = "true"
os.environ["POST_NOW"] = "true"
os.environ["REVIEW_MODE"] = "approve"

# Mock secrets (not used in dry run, but required by config.py)
os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "")
os.environ["GROQ_API_KEY"] = os.getenv("GROQ_API_KEY", "")
os.environ["SUPABASE_URL"] = "https://test.supabase.co"
os.environ["SUPABASE_SERVICE_KEY"] = "test"
os.environ["SUPABASE_BUCKET"] = "cartoon-reels"
os.environ["TELEGRAM_BOT_TOKEN"] = "test"
os.environ["TELEGRAM_CHAT_ID"] = "test"
os.environ["IG_USER_ID"] = "test"
os.environ["IG_ACCESS_TOKEN"] = "test"

# Optional: set content type (fact_short, myth_fact, top3, what_if)
# os.environ["CONTENT_TYPE"] = "fact_short"

# Add the src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "cartoon-bot", "src"))

# Mock storage and notify for local run
import types
storage = types.ModuleType("storage")
notify = types.ModuleType("notify")

STORE = {}

def get_json(key, default):
    import json
    return json.loads(json.dumps(STORE.get(key, default)))

def put_json(key, data):
    import json
    STORE[key] = json.loads(json.dumps(data))

def delete(key):
    STORE.pop(key, None)

def upload_file(path, dest, mime=None):
    print(f"📤 Would upload: {path} -> {dest}")
    return f"file://{os.path.abspath(path)}"

def cleanup(*args, **kwargs):
    pass

storage.get_json = get_json
storage.put_json = put_json
storage.delete = delete
storage.upload_file = upload_file
storage.cleanup = cleanup
sys.modules["storage"] = storage

def text(msg):
    print(f"💬 Telegram: {msg}")

def video(path, caption, url=None):
    print(f"🎥 Video ready: {path}")
    print(f"   Caption: {caption[:200]}...")
    if url:
        print(f"   URL: {url}")

def latest_command(*args, **kwargs):
    return None

notify.text = text
notify.video = video
notify.latest_command = latest_command
sys.modules["notify"] = notify

# Now run the generation
if __name__ == "__main__":
    # Check for API keys
    if not os.getenv("GEMINI_API_KEY") and not os.getenv("GROQ_API_KEY"):
        print("❌ Error: You need either GEMINI_API_KEY or GROQ_API_KEY environment variable set.")
        print("   Get a free key from:")
        print("   - Gemini: https://aistudio.google.com/app/apikey")
        print("   - Groq: https://console.groq.com/keys")
        print("\n   Then run:")
        print("   export GEMINI_API_KEY='your-key-here'")
        print("   python3 generate_one_reel.py")
        sys.exit(1)
    
    print("🎬 Starting reel generation (dry run - nothing will be posted)...\n")
    
    from lesson_main import run_lesson_generation
    run_lesson_generation()
    
    print("\n✅ Generation complete! Check the 'work' directory for output files.")
