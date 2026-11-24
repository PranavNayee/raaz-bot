#!/usr/bin/env python3
"""List all voices starting with 'C' and test them for Hinglish."""
import asyncio
import edge_tts
import os

async def find_c_voices():
    voices = await edge_tts.list_voices()
    
    # Filter voices starting with C
    c_voices = []
    for voice in voices:
        name = voice["ShortName"]
        # Extract just the voice name (e.g., "Christopher" from "en-US-ChristopherNeural")
        parts = name.split("-")
        if len(parts) >= 3:
            voice_name = parts[2].replace("Neural", "").replace("Multilingual", "")
            if voice_name.startswith("C") or voice_name.startswith("c"):
                c_voices.append({
                    "short_name": name,
                    "voice_name": voice_name,
                    "friendly": voice.get("FriendlyName", ""),
                    "gender": voice.get("Gender", ""),
                    "locale": voice.get("Locale", ""),
                    "language": voice.get("LocaleName", "")
                })
    
    # Sort by voice name
    c_voices.sort(key=lambda x: x["voice_name"])
    
    print("=" * 80)
    print("🎙️  ALL VOICES STARTING WITH 'C' (Microsoft Edge TTS)")
    print("=" * 80)
    print(f"\nFound {len(c_voices)} voices:\n")
    
    # Group by language for better organization
    english_voices = []
    indian_voices = []
    other_voices = []
    
    for v in c_voices:
        if "English (United States)" in v["language"]:
            english_voices.append(v)
        elif "India" in v["language"]:
            indian_voices.append(v)
        else:
            other_voices.append(v)
    
    # Print English (US) voices first - best for Hinglish
    if english_voices:
        print("🇺🇸 AMERICAN ENGLISH (Best for Hinglish)")
        print("-" * 80)
        for i, v in enumerate(english_voices, 1):
            print(f"{i}. {v['voice_name']}")
            print(f"   Full name: {v['short_name']}")
            print(f"   Gender: {v['gender']}")
            print(f"   Language: {v['language']}")
            print()
    
    # Print Indian voices
    if indian_voices:
        print("🇮🇳 INDIAN ENGLISH/HINDI")
        print("-" * 80)
        for i, v in enumerate(indian_voices, 1):
            print(f"{i}. {v['voice_name']}")
            print(f"   Full name: {v['short_name']}")
            print(f"   Gender: {v['gender']}")
            print(f"   Language: {v['language']}")
            print()
    
    # Print other languages
    if other_voices:
        print("🌍 OTHER LANGUAGES")
        print("-" * 80)
        for v in other_voices:
            print(f"• {v['voice_name']} ({v['gender']}) - {v['language']}")
        print()
    
    print("=" * 80)
    print("💡 RECOMMENDATIONS FOR HINGLISH:")
    print("=" * 80)
    
    recommendations = []
    for v in english_voices:
        if "Christopher" in v["voice_name"]:
            recommendations.append(("Christopher", v["short_name"], "Deep male, authoritative (CURRENT)"))
    
    for v in indian_voices:
        recommendations.append((v["voice_name"], v["short_name"], f"{v['gender']}, Indian accent"))
    
    if recommendations:
        for name, full, desc in recommendations:
            print(f"✓ {name}")
            print(f"  {full}")
            print(f"  → {desc}")
            print()
    
    return c_voices

async def test_voice_samples(voices_to_test):
    """Generate sample audio for the top C voices."""
    os.makedirs("voice_samples_c", exist_ok=True)
    
    test_text = "Tumhe pata hai ye kitna amazing hai"
    
    print("\n" + "=" * 80)
    print("🎤 GENERATING VOICE SAMPLES")
    print("=" * 80)
    print(f"Test phrase: '{test_text}'\n")
    
    # Only test English and Indian voices
    voices = [v for v in voices_to_test 
              if "United States" in v["language"] or "India" in v["language"]]
    
    for v in voices:
        try:
            output = f"voice_samples_c/{v['voice_name']}.mp3"
            communicate = edge_tts.Communicate(test_text, v["short_name"], rate="-5%", pitch="-8Hz")
            await communicate.save(output)
            print(f"✓ {v['voice_name']:20} → {output}")
        except Exception as e:
            print(f"✗ {v['voice_name']:20} → Error: {str(e)[:50]}")
    
    print("\n📁 Samples saved to: voice_samples_c/")
    print("🎧 Listen and pick your favorite!")

if __name__ == "__main__":
    c_voices = asyncio.run(find_c_voices())
    
    print("\n" + "=" * 80)
    response = input("Generate audio samples for these voices? (y/n): ").lower()
    if response == 'y':
        asyncio.run(test_voice_samples(c_voices))
    
    print("\n" + "=" * 80)
    print("NEXT STEPS:")
    print("=" * 80)
    print("1. Listen to samples in voice_samples_c/")
    print("2. Pick your favorite voice")
    print("3. Update config with: python3 set_voice.py YOUR_VOICE_NAME")
