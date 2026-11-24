#!/usr/bin/env python3
"""Find voices matching a pattern."""
import asyncio
import edge_tts

async def list_voices():
    voices = await edge_tts.list_voices()
    
    # Search for voices containing "chr" or similar
    print("🔍 Searching for voices with 'chr' pattern...\n")
    
    matches = []
    for voice in voices:
        name = voice["ShortName"].lower()
        friendly = voice.get("FriendlyName", "").lower()
        
        if "chr" in name or "chr" in friendly:
            matches.append(voice)
    
    if matches:
        print(f"Found {len(matches)} matching voice(s):\n")
        for v in matches:
            print(f"Name: {v['ShortName']}")
            print(f"Friendly: {v.get('FriendlyName', 'N/A')}")
            print(f"Gender: {v.get('Gender', 'N/A')}")
            print(f"Locale: {v.get('Locale', 'N/A')}")
            print("-" * 60)
    else:
        print("No exact matches found for 'chr'")
        print("\nSearching for similar Indian voices...\n")
        
        # Show all Indian voices
        indian_voices = [v for v in voices if v["Locale"].startswith("en-IN") or v["Locale"].startswith("hi-IN")]
        
        print(f"All available Indian voices ({len(indian_voices)}):\n")
        for v in indian_voices:
            print(f"✓ {v['ShortName']}")
            print(f"  {v.get('FriendlyName', 'N/A')}")
            print(f"  Gender: {v.get('Gender', 'N/A')} | Locale: {v.get('Locale', 'N/A')}")
            print()

if __name__ == "__main__":
    asyncio.run(list_voices())
