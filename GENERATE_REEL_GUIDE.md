# How to Generate a Reel Locally

## Quick Start

### 1. Get a Free API Key

You need either a **Gemini** or **Groq** API key (both are free):

**Option A: Gemini (Recommended)**
- Go to: https://aistudio.google.com/app/apikey
- Click "Create API Key"
- Copy your key

**Option B: Groq**
- Go to: https://console.groq.com/keys
- Sign up and create an API key
- Copy your key

### 2. Set the API Key

```bash
# For Gemini:
export GEMINI_API_KEY='your-key-here'

# OR for Groq:
export GROQ_API_KEY='your-key-here'
```

### 3. Generate Your Reel

```bash
cd /Users/pranavdipakbhainayee/Desktop/aiverse-bot
python3 generate_one_reel.py
```

This will:
- Pick a random fact from the 215-fact bank
- Generate a script using AI
- Run fact-checking (2 passes)
- Create voice narration using Edge TTS (free, no key needed)
- Render a 1080x1920 vertical video
- Generate cover images
- Save everything to the `work/` directory

**Note**: This is a DRY RUN - nothing will be posted to Instagram or YouTube.

## Output Files

After generation, check the `work/` directory:
- `final.mp4` - Your complete reel video
- `cover.jpg` - Video thumbnail
- `cover_designed.jpg` - Designed cover with "DID YOU KNOW?" branding
- `thumb.jpg` - YouTube-style thumbnail
- `mix.wav` - The complete audio soundtrack

## Content Types

By default, it generates a "fact_short". To try other formats:

```bash
# Myth vs Fact format
export CONTENT_TYPE="myth_fact"
python3 generate_one_reel.py

# Top 3 facts format
export CONTENT_TYPE="top3"
python3 generate_one_reel.py

# What if format
export CONTENT_TYPE="what_if"
python3 generate_one_reel.py
```

## Troubleshooting

**"No API keys found"**
- Make sure you exported the key in the same terminal session
- Check: `echo $GEMINI_API_KEY` should show your key

**"Fact bank exhausted"**
- The bot tracks used facts in memory during the session
- Just run the script again - it will start fresh

**"ffmpeg not found"**
- Install: `brew install ffmpeg`

**Script rejected by fact-checker**
- This is normal - the bot will automatically try the next fact
- If it happens repeatedly, it will stop to avoid wasting facts

## Video Specifications

- **Resolution**: 1080x1920 (vertical/portrait)
- **Duration**: ~10-15 seconds
- **Format**: MP4, H.264 + AAC
- **Features**:
  - Animated mascot (if MASCOT=true)
  - Background music (if MUSIC=true)
  - Word-by-word highlighting
  - Scene transitions
  - Professional voice processing

## Next Steps

To actually post to Instagram/YouTube:
1. Set up the required tokens (see README.md)
2. Configure GitHub Actions
3. Let it run automatically

For local testing, the dry run is perfect!
