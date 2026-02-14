Here's the complete `README.md`:

```markdown
# 🎙️ Hinglish Audio Processor

An AI-powered web application that processes spoken Hinglish (Hindi-English code-switched) audio and provides:

- **Accurate Code-Switched Transcript** - Preserves natural Hindi-English mixing
- **Hindi Localization** - Converts to pure Hindi (Devanagari) while preserving meaning, slang, and tone
- **Emotion Detection** - Identifies emotions per segment (excited, frustrated, informative, etc.)
- **Cultural Explanations** - Explains slang, idioms, and cultural terms for non-native speakers
- **Live Playback Sync** - Highlights transcript segments in real-time as audio plays

![Demo Screenshot](demo-screenshot.png)

---

## 🧠 What Makes This Hard

> **The AI processes raw audio directly** — not text. It simultaneously:
> - Transcribes code-switched speech (Hindi + English mixed naturally)
> - Detects emotional tone from voice and word choice
> - Localizes meaning while preserving cultural nuance
> - Identifies and explains slang/cultural references

This is significantly harder than processing pre-existing text because the model must handle:
- Accent variations
- Code-switching boundaries
- Emotional prosody
- Cultural context inference

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js (optional, for frontend server)
- Google Cloud account with Vertex AI enabled
- Service account with permissions

### 1. Clone & Setup Backend

```bash
# Navigate to backend
cd backend

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Google Cloud Credentials

1. Create a service account in Google Cloud Console
2. Grant roles:
   - `Vertex AI User`
   - `Storage Admin` (for GCS bucket)
3. Download the JSON key file
4. Place it in `backend/service.json`

### 3. Create Environment File

Create `backend/.env`:

```env
# Service account credentials
GOOGLE_APPLICATION_CREDENTIALS=./service.json

# Your GCP Project ID
GOOGLE_CLOUD_PROJECT=your-project-id

# Vertex AI region
GOOGLE_CLOUD_LOCATION=us-central1

# GCS bucket (auto-created if doesn't exist)
GCS_BUCKET_NAME=hinglish-audio-your-project-id

# Gemini model
GEMINI_MODEL=gemini-2.0-flash-001

# Local upload directory
UPLOAD_DIR=./uploads
```

### 4. Start Backend

```bash
cd backend
python main.py
```

You should see:
```
==================================================
🎙️  Hinglish Audio Processor Starting...
==================================================
✅ Service account: ./service.json
✅ Project: your-project-id
✅ Location: us-central1
✅ Model: gemini-2.0-flash-001
✅ Upload directory: ./uploads
==================================================

INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5. Start Frontend

```bash
cd frontend

# Option 1: Python server
python -m http.server 3000

# Option 2: Node.js
npx serve -p 3000

# Option 3: Just open index.html directly in browser
```

### 6. Open Application

Navigate to `http://localhost:3000` in your browser.

---

## 📁 Project Structure

```
hinglish-processor/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── models.py            # Pydantic data models
│   ├── gemini_processor.py  # Gemini/Vertex AI integration
│   ├── gcs_handler.py       # Google Cloud Storage handler
│   ├── prompts.py           # AI prompt templates
│   ├── config.py            # Configuration management
│   ├── requirements.txt     # Python dependencies
│   ├── .env                 # Environment variables (create this)
│   └── service.json         # GCP service account key (create this)
│
├── frontend/
│   ├── index.html           # Main HTML page
│   ├── styles.css           # Styling
│   └── app.js               # Frontend logic
│
└── README.md
```

---

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/health` | GET | Detailed health status |
| `/models` | GET | List available Gemini models |
| `/process-audio` | POST | Process audio file |
| `/supported-formats` | GET | List supported audio formats |

### Process Audio Request

```bash
curl -X POST "http://localhost:8000/process-audio?model=gemini-2.0-flash-001" \
  -F "file=@audio.mp3"
```

### Response Structure

```json
{
  "status": "success",
  "filename": "audio.mp3",
  "duration_seconds": 19.5,
  "transcript": [
    {
      "start_time": 0.0,
      "end_time": 5.4,
      "text": "Yaar, main bohot confused hoon about this project",
      "speaker": "Speaker 1"
    }
  ],
  "localized_hindi": [
    {
      "start_time": 0.0,
      "end_time": 5.4,
      "original": "Yaar, main bohot confused hoon about this project",
      "localized_hindi": "यार, मैं इस प्रोजेक्ट के बारे में बहुत confused हूँ"
    }
  ],
  "emotion_tags": [
    {
      "start_time": 0.0,
      "end_time": 5.4,
      "text": "Yaar, main bohot confused hoon about this project",
      "emotion": "confused",
      "confidence": 0.85
    }
  ],
  "explanations": [
    {
      "term": "Yaar",
      "explanation": "Casual term for friend/buddy",
      "context": "Common in North Indian Hindi, shows familiarity"
    }
  ]
}
```

---

## ✨ Features

### Code-Switch Detection
- **Hindi words** highlighted in orange
- **English words** highlighted in blue
- **Names/Acronyms** highlighted in purple

### Emotion Analysis
Detects emotions including:
- 😌 Casual
- 🔥 Enthusiastic
- 😤 Frustrated
- 😰 Stressed
- 📢 Informative
- 💪 Determined
- 😕 Confused
- And more...

### Live Playback Sync
- Segments highlight in real-time as audio plays
- Auto-scrolls to keep active segment visible
- Click any segment to jump to that timestamp

### Model Selection
Switch between models for testing:
- `gemini-2.0-flash-001` - Latest, fastest
- `gemini-1.5-flash-001` - Fast, efficient
- `gemini-1.5-pro-001` - Most capable

### Caching
- Client-side caching of last 3 results
- Instant results for repeated processing
- Clear cache button available

### Export
- Download results as JSON
- Includes all transcript, emotion, and explanation data

---

## 🎯 Supported Audio Formats

| Format | Extension | MIME Type |
|--------|-----------|-----------|
| MP3 | `.mp3` | `audio/mpeg` |
| WAV | `.wav` | `audio/wav` |
| M4A | `.m4a` | `audio/mp4` |
| OGG | `.ogg` | `audio/ogg` |
| WebM | `.webm` | `audio/webm` |
| FLAC | `.flac` | `audio/flac` |

**Limits:**
- Maximum file size: 25 MB
- Maximum duration: 10 minutes

---

## 🔧 Configuration Options

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account JSON | `./service.json` |
| `GOOGLE_CLOUD_PROJECT` | GCP Project ID | Required |
| `GOOGLE_CLOUD_LOCATION` | Vertex AI region | `us-central1` |
| `GCS_BUCKET_NAME` | GCS bucket for audio | Auto-generated |
| `GEMINI_MODEL` | Default Gemini model | `gemini-2.0-flash-001` |
| `UPLOAD_DIR` | Local upload directory | `./uploads` |
| `MAX_FILE_SIZE_MB` | Max upload size | `25` |

---

## 🛠️ Troubleshooting

### "Service account file not found"
```bash
# Ensure the file exists and path is correct
ls -la backend/service.json
```

### "GOOGLE_CLOUD_PROJECT not set"
```bash
# Add to .env file
echo "GOOGLE_CLOUD_PROJECT=your-project-id" >> backend/.env
```

### "Permission denied" errors
Ensure your service account has these roles:
- `roles/aiplatform.user` (Vertex AI User)
- `roles/storage.admin` (Storage Admin)

### "Bucket does not exist"
The app auto-creates buckets. If it fails:
1. Check Storage Admin permission
2. Or create manually in GCP Console

### Rate limiting (429 errors)
- Built-in retry logic handles temporary limits
- Wait 30 seconds and retry
- Consider using Gemini 1.5 Flash for lower rate limits

### SSL/Network errors
```bash
# Update certificates
pip install --upgrade certifi

# Check connectivity
python backend/test_gcs.py
```

---

## 📊 Architecture

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│                 │      │                 │      │                 │
│    Frontend     │─────▶│    FastAPI      │─────▶│   Vertex AI     │
│   (Browser)     │      │    Backend      │      │    (Gemini)     │
│                 │◀─────│                 │◀─────│                 │
└─────────────────┘      └────────┬────────┘      └─────────────────┘
                                  │
                                  ▼
                         ┌─────────────────┐
                         │  Google Cloud   │
                         │    Storage      │
                         │  (Audio Files)  │
                         └─────────────────┘
```

### Processing Pipeline

```
Audio Upload
     │
     ▼
┌─────────────────────────────────────────────┐
│  Step 1: Transcription                      │
│  - Upload to GCS                            │
│  - Gemini processes audio                   │
│  - Returns timestamped segments             │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│  Step 2: Emotion Analysis                   │
│  - Analyze transcript segments              │
│  - Detect primary emotion per segment       │
│  - Return confidence scores                 │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│  Step 3: Hindi Localization                 │
│  - Convert Hinglish to Devanagari           │
│  - Preserve tone and slang                  │
│  - Maintain emotional intensity             │
└─────────────────────────────────────────────┘
     │
     ▼
┌─────────────────────────────────────────────┐
│  Step 4: Explanation Extraction             │
│  - Identify slang/cultural terms            │
│  - Generate explanations                    │
│  - Add cultural context                     │
└─────────────────────────────────────────────┘
     │
     ▼
JSON Response to Frontend
```

---

## 🧪 Testing

### Test API Health

```bash
curl http://localhost:8000/health
```

### Test with Sample Audio

```bash
curl -X POST "http://localhost:8000/process-audio" \
  -F "file=@sample_hinglish.mp3"
```

---

## 📝 Sample Hinglish for Testing

If you need test audio, record yourself saying:

> "Yaar, main bohot confused hoon about this project. Deadline kal hai aur code mein itne bugs hain, it's crazy! Chill kar bro, we'll figure it out somehow. Haan, let's order chai and pull an all-nighter. That's the spirit! Jugaad karenge definitely."

This contains:
- Code-switching (Hindi ↔ English)
- Slang (yaar, jugaad, chill kar)
- Multiple emotions (confused, stressed, reassuring, determined)
- Cultural references (chai, all-nighter)

---

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **Google Gemini** - Multimodal AI capabilities
- **Vertex AI** - Enterprise AI platform
- **FastAPI** - Modern Python web framework

---

<p align="center">
  <strong>Built with ❤️ for the Gemini AI Hackathon</strong>
</p>

<p align="center">
  <em>Making Hinglish understanding accessible to everyone</em>
</p>
