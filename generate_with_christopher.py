#!/usr/bin/env python3
"""
Generate a reel with Christopher voice - perfect for Hinglish!
"""
import os
import sys
import shutil

# Configure Christopher voice BEFORE importing any modules
os.environ["VOICE_NAME"] = "en-US-ChristopherNeural"
os.environ["VOICE_RATE"] = "-3%"     # Optimal pacing: articulate and energetic
os.environ["VOICE_PITCH"] = "-5Hz"   # Deep, commanding radio presence
os.environ["VOICE_FX"] = "true"      # Enable voice processing

# Add the src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "cartoon-bot", "src"))

# Import required modules
import edu_render, soundtrack, tts, covers
from util import log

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
    print("🎙️  Using Christopher voice (en-US-ChristopherNeural)")
    print("    Rate: -5% | Pitch: -8Hz | Voice FX: Enabled")
    print("    Perfect for Hinglish content with deep, clear voice!\n")
    print("🎬 Generating reel...\n")
    
    # Clean and create work directory
    shutil.rmtree("work", ignore_errors=True)
    os.makedirs("work")
    
    log("🗣️ Generating voice narration with Christopher (deep male voice)...")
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
    
    # Import config to get voice filter
    import config as C
    
    levels = soundtrack.build(
        [v[0] for v in voices],
        [s["start"] for s in scenes],
        total,
        "work/mix.wav",
        edu_render.FPS,
        music=False,
        voice_af=C.VOICE_FILTER  # Apply professional voice filter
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
    
    print("\n" + "="*70)
    print("🎉 SUCCESS! Reel generated with CHRISTOPHER VOICE!")
    print("="*70)
    print(f"\n🎙️  Voice: en-US-ChristopherNeural (Deep male, perfect for Hinglish)")
    print(f"    • Rate: -5% (slower, more authoritative)")
    print(f"    • Pitch: -8Hz (deeper tone)")
    print(f"    • Voice FX: Enabled (radio-quality processing)")
    print(f"\n📁 Output files in 'work/' directory:")
    print(f"   • final.mp4 - Your reel ({total:.1f}s, {size_mb:.1f} MB)")
    print(f"   • cover.jpg, cover_did_you_know.jpg, thumb.jpg")
    print(f"   • mix.wav - Processed audio")
    print("\n💡 Listen to the difference!")
    print("   open work/final.mp4")
    print("\n🎯 To use this voice permanently:")
    print("   Edit cartoon-bot/src/config.py")
    print("   Set: VOICE_NAME = 'en-US-ChristopherNeural'")
    print("        VOICE_RATE = '-5%'")
    print("        VOICE_PITCH = '-8Hz'")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
