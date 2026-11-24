#!/usr/bin/env python3
"""
List and test Gemini TTS voices.
Gemini TTS offers more natural, expressive voices than Edge TTS.
"""
import os
import sys

# Set API key
if not os.getenv("GEMINI_API_KEY"):
    print("❌ Error: GEMINI_API_KEY environment variable not set")
    print("\n🔑 Get a free API key from: https://aistudio.google.com/app/apikey")
    print("\nThen run:")
    print("  export GEMINI_API_KEY='your-key-here'")
    print("  python3 list_gemini_voices.py")
    sys.exit(1)

print("=" * 80)
print("🎙️  GEMINI TTS VOICES")
print("=" * 80)
print("\nGemini TTS offers natural, human-like voices with emotional expression.")
print("Perfect for engaging Hinglish content!\n")

# Available Gemini voices
GEMINI_VOICES = [
    {
        "name": "Aoede",
        "description": "Expressive female voice, versatile",
        "best_for": "Storytelling, educational content"
    },
    {
        "name": "Charon",
        "description": "Deep, authoritative male voice",
        "best_for": "Facts, serious content, announcements"
    },
    {
        "name": "Fenrir",
        "description": "Strong, confident male voice",
        "best_for": "Tech content, tutorials, commands"
    },
    {
        "name": "Kore",
        "description": "Warm, friendly female voice",
        "best_for": "Casual content, approachable style"
    },
    {
        "name": "Orus",
        "description": "Mature, professional male voice",
        "best_for": "Business, professional content"
    },
    {
        "name": "Puck",
        "description": "Playful, energetic voice",
        "best_for": "Fun facts, entertainment"
    },
    {
        "name": "Iapetus",
        "description": "Calm, measured male voice",
        "best_for": "Relaxing content, meditation"
    },
]

print("📋 AVAILABLE VOICES:")
print("-" * 80)

for i, voice in enumerate(GEMINI_VOICES, 1):
    print(f"{i}. {voice['name']}")
    print(f"   Description: {voice['description']}")
    print(f"   Best for: {voice['best_for']}")
    print()

print("=" * 80)
print("💡 TOP RECOMMENDATIONS FOR HINGLISH FACTS:")
print("=" * 80)
print()
print("🥇 Charon")
print("   → Deep, authoritative male voice")
print("   → Perfect for 'Did You Know' facts")
print("   → Commands attention")
print("   → RECOMMENDED for your content")
print()
print("🥈 Fenrir")
print("   → Strong, confident male voice")
print("   → Great for tech and science facts")
print("   → Energetic delivery")
print()
print("🥉 Orus")
print("   → Mature, professional male voice")
print("   → Credible, trustworthy tone")
print("   → Good for serious topics")
print()

print("=" * 80)
print("🎯 CURRENT CONFIGURATION")
print("=" * 80)

# Check current config
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "cartoon-bot", "src"))
try:
    import config as C
    print(f"TTS Provider: {C.TTS_PROVIDER}")
    print(f"Gemini Voice: {C.GEMINI_VOICE}")
    print(f"Edge Voice (fallback): {C.VOICE_NAME}")
except Exception as e:
    print(f"Could not load config: {e}")

print()
print("=" * 80)
print("🔧 HOW TO CONFIGURE")
print("=" * 80)
print()
print("Edit: cartoon-bot/src/config.py")
print()
print("For Gemini TTS:")
print("  TTS_PROVIDER = 'gemini'")
print("  GEMINI_VOICE = 'Charon'  # or 'Fenrir', 'Orus', etc.")
print()
print("Or use environment variables:")
print("  export TTS_PROVIDER='gemini'")
print("  export GEMINI_VOICE='Charon'")
print()
print("Then generate a reel to test!")
print()
