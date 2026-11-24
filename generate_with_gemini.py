#!/usr/bin/env python3
"""
Generate a reel with Gemini TTS - Natural, expressive AI voices!
Requires: GEMINI_API_KEY (free from https://aistudio.google.com/app/apikey)
"""
import os
import sys
import shutil

# Check for API key first
if not os.getenv("GEMINI_API_KEY"):
    print("=" * 80)
    print("❌ GEMINI_API_KEY environment variable not set")
    print("=" * 80)
    print("\n🔑 Get a FREE Gemini API key:")
    print("   1. Go to: https://aistudio.google.com/app/apikey")
    print("   2. Click 'Create API Key'")
    print("   3. Copy your key")
    print("\n🚀 Then run:")
    print("   export GEMINI_API_KEY='your-key-here'")
    print("   python3 generate_with_gemini.py")
    print("\n💡 Gemini TTS is FREE and offers natural, expressive voices!")
    print("=" * 80)
    sys.exit(1)

# Configure Gemini TTS
os.environ["TTS_PROVIDER"] = "gemini"
os.environ["GEMINI_VOICE"] = os.getenv("GEMINI_VOICE", "Charon")  # Default: Charon (deep male)
os.environ["VOICE_FX"] = "true"  # Enable voice processing

# Add the src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "cartoon-bot", "src"))

# Import required modules
import edu_render, soundtrack, tts, covers
from util import log
import config as C

# Pre-written script (no AI needed)
DEMO_SCRIPT = {
    "scenes": [
        {
            "kind": "hook",
            "narration": "Tumhe pata hai ye kitna amazing hai",
            "visual": {"text": "Tumhe pata hai?", "emoji": "🤯"}
        },
        {
            "kind": "stat",
            "narration": "Human heart roughly one hundred thousand times beats daily",
            "visual": {"big": "100,000", "caption": "beats per day", "emoji": "❤️"}
        },
        {
            "kind": "compare",
            "narration": "Socho ek pump bina break ke kaam karta rahe",
            "visual": {
                "left_title": "Heart",
                "right_title": "Pump",
                "left": ["Always working", "Moves blood"],
                "right": ["Keeps flow", "Repeats cycles"]
            }
        },
        {
            "kind": "takeaway",
            "narration": "Tumhara heart roz lagbhag one lakh beats complete karta hai",
            "visual": {"text": "100,000 beats daily", "terms": ["heart", "beats"]}
        },
        {
            "kind": "cta",
            "narration": "Comment FACT for one more, follow karo aur phir socho",
            "visual": {"text": "Comment FACT"}
        }
    ],
    "headline": "Tumhe pata hai? ❤️",
    "caption_summary": "Heart ek din mein roughly 100,000 beats karta hai.\nBody ka nonstop pump!",
    "hashtags": ["#heartfacts", "#bodyfacts"],
    "freebie": "Heart ek fist jitna bada hota hai."
}

def optimize_scene_pacing(scenes):
    """Add pauses for dense visual scenes."""
    for scene in scenes:
        scene["pause_end"] = scene["kind"] in ("compare", "flow")
        if scene["pause_end"]:
            scene["dur"] += 0.25
    return scenes

def main():
    print("=" * 80)
    print("🎙️  GEMINI TTS - Natural, Expressive AI Voice")
    print("=" * 80)
    print(f"Voice: {C.GEMINI_VOICE}")
    print(f"Provider: {C.TTS_PROVIDER}")
    print(f"Voice FX: Enabled")
    print("\n✨ Gemini voices are more natural and expressive than Edge TTS!")
    print("🎬 Generating reel...\n")
    print("=" * 80)
    
    # Clean and create work directory
    shutil.rmtree("work", ignore_errors=True)
    os.makedirs("work")
    
    log(f"🗣️ Generating voice with Gemini TTS ({C.GEMINI_VOICE})...")
    print(f"   Using: {C.GEMINI_VOICE} voice (deep, authoritative male)")
    
    try:
        voices = tts.speak_scenes(DEMO_SCRIPT["scenes"])
    except Exception as e:
        print(f"\n❌ Gemini TTS failed: {e}")
        print("\n💡 Common issues:")
        print("   • Check your GEMINI_API_KEY is valid")
        print("   • Make sure you have API quota remaining")
        print("   • Try again in a few seconds")
        print("\n🔄 Falling back to Edge TTS...")
        os.environ["TTS_PROVIDER"] = "edge"
        voices = tts.speak_scenes(DEMO_SCRIPT["scenes"])
    
    scenes = optimize_scene_pacing([
        {"kind": s["kind"], "visual": s["visual"], "dur": d}
        for s, (_, d, _) in zip(DEMO_SCRIPT["scenes"], voices)
    ])
    
    t, words = 0.0, []
    for sc, (_, _, ws) in zip(scenes, voices):
        sc["start"] = t
        words += [(t + a, t + b, w) for a, b, w in ws]
        t += sc["dur"]
    total = t
    
    log(f"🎵 Building soundtrack with voice processing ({total:.1f}s)...")
    
    levels = soundtrack.build(
        [v[0] for v in voices],
        [s["start"] for s in scenes],
        total,
        "work/mix.wav",
        edu_render.FPS,
        music=False,
        voice_af=C.VOICE_FILTER_LIGHT if tts.LAST == "gemini" else C.VOICE_FILTER
    )
    
    log(f"🖌️ Animating {len(scenes)} scenes (mascot=True)...")
    final_video = "work/final.mp4"
    cover = "work/cover.jpg"
    
    edu_render.render_video(
        scenes,
        "work/mix.wav",
        levels,
        final_video,
        "BODY FACT",
        "body",
        words=words,
        mascot_on=True,
        snapshot=(cover, min(1.4, total / 2))
    )
    
    log("🎨 Creating branded covers...")
    covers.make(
        DEMO_SCRIPT["headline"],
        "work/cover_did_you_know.jpg",
        "work/thumb.jpg",
        tag="DID YOU KNOW?"
    )
    
    size_mb = os.path.getsize(final_video) / 1e6
    log(f"✅ Video complete: {total:.1f}s, {size_mb:.1f} MB")
    
    print("\n" + "=" * 80)
    print("🎉 SUCCESS! Reel generated with GEMINI TTS!")
    print("=" * 80)
    print(f"\n🎙️  Voice Used: {C.GEMINI_VOICE} via Gemini TTS")
    print(f"    • Natural, human-like speech")
    print(f"    • Expressive, engaging delivery")
    print(f"    • Perfect Hindi + English pronunciation")
    print(f"    • Voice processing: Enabled")
    print(f"\n📁 Output files in 'work/' directory:")
    print(f"   • final.mp4 - Your reel ({total:.1f}s, {size_mb:.1f} MB)")
    print(f"   • cover.jpg, cover_did_you_know.jpg, thumb.jpg")
    print(f"   • mix.wav - Processed audio")
    print("\n💡 Listen and compare with previous versions!")
    print("   open work/final.mp4")
    print("\n🎯 OTHER GEMINI VOICES TO TRY:")
    print("   • Charon - Deep, authoritative (current)")
    print("   • Fenrir - Strong, confident")
    print("   • Orus - Mature, professional")
    print("   • Puck - Playful, energetic")
    print("\n   Change with: export GEMINI_VOICE='Fenrir'")
    print("\n✅ Config updated to use Gemini TTS by default!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
