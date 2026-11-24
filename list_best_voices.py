#!/usr/bin/env python3
"""List the BEST voices for Hinglish content - male voices with deep, clear tones."""
import asyncio
import edge_tts
import os

async def find_best_hinglish_voices():
    voices = await edge_tts.list_voices()
    
    # Filter for the best Hinglish voices
    # Criteria: US English or Indian English, Male, Neural quality
    best_voices = []
    
    for voice in voices:
        name = voice["ShortName"]
        locale = voice.get("Locale", "")
        gender = voice.get("Gender", "")
        
        # Focus on US English (best for Hinglish) and Indian English
        if (locale.startswith("en-US") or locale.startswith("en-IN")) and gender == "Male":
            parts = name.split("-")
            voice_name = parts[2].replace("Neural", "").replace("Multilingual", "") if len(parts) >= 3 else name
            
            best_voices.append({
                "voice_name": voice_name,
                "short_name": name,
                "gender": gender,
                "locale": locale,
                "language": voice.get("LocaleName", ""),
                "starts_with": voice_name[0].upper() if voice_name else ""
            })
    
    # Sort by name
    best_voices.sort(key=lambda x: x["voice_name"])
    
    print("=" * 90)
    print("🎙️  BEST MALE VOICES FOR HINGLISH CONTENT")
    print("=" * 90)
    print(f"\nTotal: {len(best_voices)} voices\n")
    
    # Group by first letter
    from collections import defaultdict
    by_letter = defaultdict(list)
    for v in best_voices:
        by_letter[v["starts_with"]].append(v)
    
    # Print voices starting with C first
    if "C" in by_letter:
        print("🔤 VOICES STARTING WITH 'C'")
        print("-" * 90)
        for v in by_letter["C"]:
            emoji = "🇺🇸" if "United States" in v["language"] else "🇮🇳"
            current = " ⭐ CURRENT" if v["voice_name"] == "Christopher" else ""
            print(f"{emoji} {v['voice_name']}{current}")
            print(f"   {v['short_name']}")
            print(f"   {v['language']}")
            print()
    
    # Print all US English voices (best for Hinglish)
    us_voices = [v for v in best_voices if "United States" in v["language"]]
    if us_voices:
        print("🇺🇸 ALL AMERICAN ENGLISH MALE VOICES (Top Choice for Hinglish)")
        print("-" * 90)
        for i, v in enumerate(us_voices, 1):
            current = " ⭐ CURRENT" if v["voice_name"] == "Christopher" else ""
            print(f"{i}. {v['voice_name']}{current}")
            print(f"   {v['short_name']}")
            print()
    
    # Print Indian English voices
    in_voices = [v for v in best_voices if "India" in v["language"]]
    if in_voices:
        print("🇮🇳 INDIAN ENGLISH MALE VOICES")
        print("-" * 90)
        for i, v in enumerate(in_voices, 1):
            print(f"{i}. {v['voice_name']}")
            print(f"   {v['short_name']}")
            print()
    
    print("=" * 90)
    print("💡 TOP RECOMMENDATIONS FOR HINGLISH:")
    print("=" * 90)
    
    recommendations = [
        ("Christopher", "en-US-ChristopherNeural", "⭐ Deep, authoritative, perfect clarity (CURRENT)"),
        ("Brian", "en-US-BrianNeural", "Natural, conversational male voice"),
        ("Eric", "en-US-EricNeural", "Professional, clear male voice"),
        ("Guy", "en-US-GuyNeural", "Mature, deep male voice"),
        ("Davis", "en-US-DavisNeural", "Warm, friendly male voice"),
        ("Jason", "en-US-JasonNeural", "Young, energetic male voice"),
        ("Tony", "en-US-TonyNeural", "Confident, bold male voice"),
    ]
    
    for name, full, desc in recommendations:
        print(f"✓ {name}")
        print(f"  {full}")
        print(f"  → {desc}")
        print()
    
    return best_voices

async def test_top_voices():
    """Generate samples for top voices."""
    os.makedirs("voice_samples_best", exist_ok=True)
    
    test_phrases = [
        ("hook", "Tumhe pata hai ye kitna amazing hai"),
        ("fact", "Human heart roughly one hundred thousand times beats daily"),
        ("hinglish", "Comment FACT for one more, follow karo aur phir socho"),
    ]
    
    # Test these voices
    test_voices = [
        ("Christopher", "en-US-ChristopherNeural"),
        ("Brian", "en-US-BrianNeural"),
        ("Eric", "en-US-EricNeural"),
        ("Guy", "en-US-GuyNeural"),
        ("Davis", "en-US-DavisNeural"),
        ("Jason", "en-US-JasonNeural"),
        ("Tony", "en-US-TonyNeural"),
    ]
    
    print("\n" + "=" * 90)
    print("🎤 GENERATING COMPARISON SAMPLES")
    print("=" * 90)
    print("Settings: Rate -5%, Pitch -8Hz (deep, authoritative)\n")
    
    for voice_name, full_name in test_voices:
        print(f"\n🎙️  {voice_name} ({full_name})")
        for phrase_name, text in test_phrases:
            try:
                output = f"voice_samples_best/{voice_name}_{phrase_name}.mp3"
                communicate = edge_tts.Communicate(text, full_name, rate="-5%", pitch="-8Hz")
                await communicate.save(output)
                print(f"   ✓ {phrase_name}")
            except Exception as e:
                print(f"   ✗ {phrase_name} - Error: {str(e)[:50]}")
    
    print("\n" + "=" * 90)
    print("✅ All samples generated!")
    print("📁 Location: voice_samples_best/")
    print("\n🎧 HOW TO LISTEN:")
    print("   1. Open voice_samples_best/ folder")
    print("   2. Compare: Christopher_hook.mp3, Brian_hook.mp3, Guy_hook.mp3, etc.")
    print("   3. Pick your favorite voice!")

if __name__ == "__main__":
    asyncio.run(find_best_hinglish_voices())
    
    print("\n" + "=" * 90)
    response = input("Generate comparison samples for all top voices? (y/n): ").lower()
    if response == 'y':
        asyncio.run(test_top_voices())
        
        print("\n" + "=" * 90)
        print("🎯 TO CHANGE VOICE:")
        print("=" * 90)
        print("Edit: cartoon-bot/src/config.py")
        print("Change: VOICE_NAME = 'en-US-YourChoiceNeural'")
        print("\nExample for Brian:")
        print("  VOICE_NAME = 'en-US-BrianNeural'")
