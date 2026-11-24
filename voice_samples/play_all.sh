#!/bin/bash
# Voice Comparison Script
# Play samples for each voice to compare

echo "🎧 Voice Sample Comparison"
echo "=========================="
echo ""

for voice in voice_samples/*.mp3; do
    voice_name=$(basename "$voice" | cut -d'_' -f1-3)
    echo "▶️  Playing: $voice_name"
    afplay "$voice"
    echo ""
done

echo "✅ Comparison complete!"
