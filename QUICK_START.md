# 🚀 Quick Start Guide - Generate Reels

## 🎙️ Current Setup

✅ **Voice System**: Gemini TTS (natural, expressive AI voices)  
✅ **Default Voice**: Charon (deep, authoritative male)  
✅ **Fallback**: Edge TTS (if Gemini fails)  
✅ **Language**: Hinglish (Hindi + English mix)  
✅ **Format**: 1080×1920 vertical (Instagram/YouTube Shorts)  

---

## ⚡ Generate a Reel (3 options)

### Option 1: Gemini TTS (Best Quality) ⭐

```bash
export GEMINI_API_KEY='your-key-here'
python3 generate_with_gemini.py
```

**Get free key**: https://aistudio.google.com/app/apikey

### Option 2: Edge TTS (No API Key)

```bash
python3 generate_demo_reel.py
```

### Option 3: AI-Generated Content

```bash
export GEMINI_API_KEY='your-key-here'
python3 generate_one_reel.py
```

---

## 🎭 Change Voice

### Gemini Voices (Natural & Expressive)

```bash
export GEMINI_VOICE='Charon'    # Deep, authoritative ⭐
export GEMINI_VOICE='Fenrir'    # Strong, confident
export GEMINI_VOICE='Orus'      # Mature, professional
export GEMINI_VOICE='Puck'      # Playful, fun
```

### Edge Voices (Fallback)

Edit `cartoon-bot/src/config.py`:
```python
VOICE_NAME = 'en-US-ChristopherNeural'  # Deep American male
```

---

## 📁 Output Location

All files are saved in the `work/` directory:

- `final.mp4` - Your complete reel
- `cover_did_you_know.jpg` - Instagram cover
- `thumb.jpg` - YouTube thumbnail
- `mix.wav` - Audio track

**Watch your reel**: `open work/final.mp4`

---

## 🎨 Content Formats

```bash
export CONTENT_TYPE='fact_short'   # Default - single fact
export CONTENT_TYPE='myth_fact'    # Myth vs Fact comparison
export CONTENT_TYPE='top3'         # Top 3 facts in one category
export CONTENT_TYPE='what_if'      # What if scenarios
```

---

## 📊 Fact Bank

- **215 verified facts** across 8 categories
- Categories: Space, Body, Animals, Science, India, History, Food, Mind
- **Never repeats** - tracks used facts
- **Fact-checked** - 2 AI passes before posting

---

## 🔧 Customization

### Voice Settings (config.py)

```python
TTS_PROVIDER = "gemini"          # or "edge" or "auto"
GEMINI_VOICE = "Charon"          # Gemini voice name
VOICE_FX = True                  # Professional audio processing
MASCOT = True                    # Animated mascot
MUSIC = False                    # Background music
```

### Language Mode

```python
LANGUAGE_MODE = "hinglish"       # Hindi + English (default)
LANGUAGE_MODE = "english_only"   # English only
LANGUAGE_MODE = "hindi_only"     # Hindi only
```

---

## 📚 Documentation

- `GEMINI_TTS_GUIDE.md` - Detailed Gemini TTS guide
- `VOICE_CONFIGURED.md` - Voice configuration details
- `GENERATE_REEL_GUIDE.md` - Full generation guide
- `README.md` - Complete bot documentation

---

## 🎯 Recommended Workflow

### 1. Test Voices

```bash
# Try Gemini Charon (deep, authoritative)
export GEMINI_API_KEY='your-key'
export GEMINI_VOICE='Charon'
python3 generate_with_gemini.py
open work/final.mp4

# Try Gemini Fenrir (strong, confident)
export GEMINI_VOICE='Fenrir'
python3 generate_with_gemini.py
open work/final.mp4

# Pick your favorite!
```

### 2. Generate Content

```bash
# Once you found your voice, generate reels
export GEMINI_VOICE='Charon'
python3 generate_one_reel.py
```

### 3. Review & Adjust

- Watch the reel
- Check pronunciation
- Adjust voice/pitch if needed
- Generate more!

---

## 💡 Pro Tips

✅ **Charon voice** is perfect for "Did You Know" facts  
✅ **Enable Voice FX** for professional sound quality  
✅ **Test multiple voices** before committing  
✅ **Hinglish mode** works best for Indian audience  
✅ **Dry run first** before enabling auto-posting  

---

## 🆘 Quick Troubleshooting

| Issue | Solution |
|-------|----------|
| No API key | Get free key: https://aistudio.google.com/app/apikey |
| Gemini quota exceeded | Wait or use Edge TTS as fallback |
| Voice not clear | Try Charon voice with Voice FX enabled |
| File not found | Check you're in the right directory |
| ffmpeg error | Install: `brew install ffmpeg` |

---

## 🎉 You're Ready!

Your bot is configured with:
- ✅ Natural Gemini TTS voices
- ✅ Professional audio processing
- ✅ 215 verified facts
- ✅ Automated rendering
- ✅ Multiple format support

**Start generating viral reels now!** 🚀

```bash
export GEMINI_API_KEY='your-key'
python3 generate_with_gemini.py
```

---

**Last Updated**: November 20, 2026  
**Bot Version**: TumhePataHai (aiverse-bot)  
**Status**: Production Ready ✅
