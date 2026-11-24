# 🎙️ Gemini TTS - Natural AI Voices for Your Reels

## ✨ Why Gemini TTS?

Gemini TTS offers **more natural, expressive, human-like voices** compared to Edge TTS:

✅ **Natural intonation** - Sounds like a real person, not robotic  
✅ **Emotional expression** - Can convey excitement, authority, warmth  
✅ **Better pacing** - Natural rhythm and flow  
✅ **Perfect for Hinglish** - Handles Hindi + English mix smoothly  
✅ **FREE** - No cost with Gemini API key  

## 🔑 Get Your Free API Key

1. Go to: **https://aistudio.google.com/app/apikey**
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy your key

**No credit card required!** Gemini API is free for personal use.

## 🎭 Available Voices

| Voice | Description | Best For |
|-------|-------------|----------|
| **Charon** ⭐ | Deep, authoritative male | Facts, announcements, serious content |
| **Fenrir** | Strong, confident male | Tech, tutorials, commands |
| **Orus** | Mature, professional male | Business, credible content |
| **Aoede** | Expressive female | Storytelling, educational |
| **Kore** | Warm, friendly female | Casual, approachable style |
| **Puck** | Playful, energetic | Fun facts, entertainment |
| **Iapetus** | Calm, measured male | Relaxing, meditation |

**⭐ Recommended for "Did You Know" facts: Charon**

## 🚀 Quick Start

### 1. Set Your API Key

```bash
export GEMINI_API_KEY='your-key-here'
```

### 2. Generate a Reel

```bash
cd /Users/pranavdipakbhainayee/Desktop/aiverse-bot
python3 generate_with_gemini.py
```

That's it! Your reel will use Gemini TTS with the Charon voice.

## 🎨 Try Different Voices

```bash
# Deep, authoritative (default)
export GEMINI_VOICE='Charon'
python3 generate_with_gemini.py

# Strong, confident
export GEMINI_VOICE='Fenrir'
python3 generate_with_gemini.py

# Mature, professional
export GEMINI_VOICE='Orus'
python3 generate_with_gemini.py

# Playful, fun
export GEMINI_VOICE='Puck'
python3 generate_with_gemini.py
```

## ⚙️ Configuration

The config has been updated in `cartoon-bot/src/config.py`:

```python
TTS_PROVIDER = "gemini"        # Use Gemini TTS
GEMINI_VOICE = "Charon"        # Deep male voice
```

**All future reels will use Gemini TTS automatically!**

## 🆚 Gemini vs Edge TTS

| Feature | Gemini TTS | Edge TTS (old) |
|---------|-----------|----------------|
| Naturalness | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Expression | ⭐⭐⭐⭐⭐ | ⭐⭐ |
| Hinglish | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Cost | FREE | FREE |
| Setup | API key needed | No setup |
| Reliability | Quota limits | Always works |

## 🔄 Fallback System

If Gemini TTS fails (quota exceeded, API issues), the bot **automatically falls back to Edge TTS**.

You never lose a reel generation!

## 💡 Tips for Best Results

1. **Use Charon voice** for authoritative "Did You Know" facts
2. **Use Puck voice** for fun, playful content
3. **Enable Voice FX** for professional polish (already enabled)
4. **Test different voices** to find your brand's perfect sound

## 🎯 Voice Characteristics

### Charon (Recommended)
- **Tone**: Deep, commanding, authoritative
- **Energy**: Confident but controlled
- **Best line**: "Tumhe pata hai ye kitna amazing hai" (sounds powerful!)
- **Use for**: Facts, science, serious topics

### Fenrir
- **Tone**: Strong, energetic, direct
- **Energy**: High, assertive
- **Best line**: Tech explanations, tutorials
- **Use for**: How-to, tech content, action

### Orus
- **Tone**: Mature, professional, credible
- **Energy**: Calm confidence
- **Best line**: Business facts, history
- **Use for**: Professional, business content

### Puck
- **Tone**: Playful, fun, lighthearted
- **Energy**: High, entertaining
- **Best line**: Fun facts, quirky trivia
- **Use for**: Entertainment, viral content

## 📊 Output Comparison

Generate the same reel with different voices:

```bash
# Generate with Charon
export GEMINI_VOICE='Charon'
python3 generate_with_gemini.py
mv work/final.mp4 charon_reel.mp4

# Generate with Fenrir
export GEMINI_VOICE='Fenrir'
python3 generate_with_gemini.py
mv work/final.mp4 fenrir_reel.mp4

# Compare both!
```

## 🐛 Troubleshooting

**"GEMINI_API_KEY not set"**
- Run: `export GEMINI_API_KEY='your-key'`
- Check: `echo $GEMINI_API_KEY` should show your key

**"Quota exceeded"**
- Gemini has free daily limits
- Wait a few hours and try again
- Or bot automatically uses Edge TTS as fallback

**"Invalid API key"**
- Get a new key from: https://aistudio.google.com/app/apikey
- Make sure you copied it correctly

**Voice sounds flat**
- Try a different voice (Charon is most expressive)
- Gemini voices are already optimized for natural speech

## 🎬 Generate with AI Content

Once you have the voice you like, generate reels with AI-generated facts:

```bash
export GEMINI_API_KEY='your-key'
export GEMINI_VOICE='Charon'
python3 generate_one_reel.py
```

This will:
1. Pick a random fact from the 215-fact bank
2. Generate a script with AI
3. Use Gemini TTS for voice
4. Render the complete reel

## ✅ Configuration Summary

**Updated files:**
- `cartoon-bot/src/config.py` - TTS_PROVIDER set to "gemini"

**Current settings:**
- TTS Provider: Gemini (with Edge fallback)
- Voice: Charon (deep, authoritative male)
- Voice FX: Enabled (professional processing)
- Language: Hinglish (perfect mix)

## 🚀 Ready to Go!

Your bot is now configured to use **Gemini TTS** for natural, expressive voices.

**Every reel will sound more human, engaging, and professional!**

---

**Updated**: November 20, 2026  
**Status**: ✅ Gemini TTS Configured  
**Default Voice**: Charon (deep male)  
**Fallback**: Edge TTS (automatic)  
