# GeminiShop - AI Shopping Assistant

A voice-first AI shopping assistant that watches your screen while you browse shopping websites, tracks products on command, researches better prices, and syncs everything to Google Sheets. Built for the **Google Gemini Live Agent Challenge** (Live Agents category).

> **🚀 Google Cloud Deployment Required**: This app uses Google Cloud Run for its research backend to meet hackathon judging criteria. See [DEPLOY_CLOUD_RUN.md](DEPLOY_CLOUD_RUN.md) for deployment instructions.

## What It Does

- **Sees your screen** via real-time screen capture (~1 FPS)
- **Hears your voice** via microphone streaming
- **Speaks back** with natural audio responses
- **Extracts product details** (name, price, URL, specs) from whatever's on screen
- **Tracks items** in a sidebar list with category-specific details
- **Compares products** side-by-side on voice command
- **Researches prices** across 10+ retailers using ADK agents with Google Search
- **Syncs to Google Sheets** with intelligent deduplication
- **Manages shopping sessions** organized by category (telescopes, cars, houses, electronics, flights, furniture)

## Demo Commands

| Say this... | What happens |
|---|---|
| "Save this" / "Track this" | Extracts product details from screen and adds to list |
| "What have I saved?" | Lists all tracked items |
| "Compare 1 and 2" | Compares two saved items with an opinionated summary |
| "Remove item 3" | Removes an item from the list |
| "Start a telescope session" | Creates a new session with telescope-specific field tracking |
| "Research this" / "Find this cheaper" | Searches 10+ retailers for better prices and deals |
| "Find alternatives" | Discovers comparable products in the same category |
| "Save these to a sheet" | Syncs tracked items to Google Sheets |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│ DESKTOP APP (Python + PyQt6)                                │
│                                                              │
│  ┌──────────────────────┐  ┌──────────────────────────────┐ │
│  │ Presentation Layer   │  │  Core Async Engine           │ │
│  │  - Tracked Items UI  │  │  - Gemini Live Session       │ │
│  │  - Sheets Panel      │  │  - Audio Manager (mic+speak) │ │
│  │  - Research Panel    │  │  - Screen Capture (mss)      │ │
│  │  - Dark Theme        │  │  - 8 Tool Handlers           │ │
│  └──────────────────────┘  └──────────────────────────────┘ │
│                     │                  │                     │
│                     └──────┬───────────┘                     │
└────────────────────────────┼─────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ▼                    ▼                    ▼
┌───────────────┐  ┌──────────────────┐  ┌───────────────────┐
│ Gemini Live   │  │ Google Cloud Run │  │ Google Sheets API │
│ API           │  │ (REQUIRED)       │  │                   │
│ Voice+Vision  │  │                  │  │ OAuth + Dedup     │
└───────────────┘  │ FastAPI Service  │  └───────────────────┘
                   │ ADK Agents       │
                   │ google_search    │
                   └──────────────────┘
```

**Hybrid Architecture**: Desktop app runs locally for real-time voice/vision. Research backend runs on Google Cloud Run (required for hackathon judging criteria).

---

## 🚀 Google Cloud Run Deployment (REQUIRED)

**For the hackathon, you MUST deploy the research backend to Google Cloud Run.**

See **[DEPLOY_CLOUD_RUN.md](DEPLOY_CLOUD_RUN.md)** for complete deployment instructions.

**Quick Deploy:**

```bash
# 1. Install Google Cloud CLI: https://cloud.google.com/sdk/docs/install
# 2. Set your API key in .env:
#    GOOGLE_API_KEY=your-key-here

# 3. Deploy (one command):
deploy.bat

# 4. Copy the service URL and add to .env:
#    CLOUD_RUN_URL=https://geminishop-research-XXXXX.a.run.app
```

After deployment, the desktop app will call your Cloud Run service for product research.

**What gets deployed:**
- ADK research agents (from `agents/` folder)
- FastAPI service with `/research` and `/alternatives` endpoints
- Runs on Google Cloud Run in `us-central1`
- Free tier covers hackathon demo usage

---

## Reproducible Testing Instructions

Follow these steps to set up and test GeminiShop on your own machine.

### Prerequisites

- **Python 3.11+**
- **Windows 10/11** (tested on Windows; macOS/Linux should work but overlays may differ)
- A **microphone** and **speakers** (or headphones)
- A **Google AI Studio API key** ([get one here](https://aistudio.google.com/apikey))
- *(Optional, for Sheets sync)* A `credentials.json` file from [Google Cloud Console](https://console.cloud.google.com/) with OAuth Desktop Client ID (scopes: Google Sheets + Google Drive)

### Step 1: Clone and Install

```bash
git clone https://github.com/YOUR_USERNAME/GeminiShoppingTracker.git
cd GeminiShoppingTracker

python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate

pip install -r requirements.txt
```

> **Note on PyAudio**: On some systems you may need to install PyAudio separately. On Windows, `pip install pyaudio` usually works. On Ubuntu/Debian: `sudo apt-get install portaudio19-dev && pip install pyaudio`. On macOS: `brew install portaudio && pip install pyaudio`.

### Step 2: Get Your API Key

Get a Google AI Studio API key from [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)

You'll enter this in the app's Settings dialog on first run (see Step 4 below).

*(Optional)* For Google Sheets integration, place your `credentials.json` (OAuth Desktop Client ID) in the project root.

### Step 3: Run the App

```bash
python main.py
```

On first run, you'll see a welcome dialog asking for your API key:
1. **Enter your API key** from Google AI Studio
2. *(Optional)* Click **"Test Key"** to verify it works
3. Click **"Save"** to store it securely in Windows Credential Manager

The app window will open. You should see:
- A dark-themed sidebar on the left with session controls
- A tabbed panel on the right (Tracked Items, Google Sheets, Research)
- Status indicators at the bottom (connection, mic, screen capture)

> **Tip**: You can change your API key anytime via **File → Settings** (Ctrl+,)

### Step 4: Connect and Test

1. **Select a monitor** from the dropdown (the one you'll browse shopping sites on)
2. The app automatically connects on startup
3. **Wait for Gemini to greet you** — it should speak first after connecting

### Step 5: Test Core Features

Open a shopping website (Amazon, Best Buy, Walmart, etc.) on the tracked monitor and try these commands:

| Test | Voice Command | Expected Result |
|---|---|---|
| **Save a product** | Browse to a product page, then say "Save this" | Product appears in the Tracked Items tab with name, price, and details |
| **Save via button** | Click the floating save button on the tracked monitor | Same as above — forces a fresh screenshot for accurate extraction |
| **List items** | "What have I saved?" | Gemini reads back your saved items |
| **Compare items** | Save 2+ items, then say "Compare 1 and 2" | Gemini gives a side-by-side comparison with a recommendation |
| **Remove item** | "Remove item 1" | Item disappears from the sidebar |
| **Start a session** | "Start a telescope session" | Session panel updates, field tracking switches to telescope-specific details |
| **Research** | "Research this" or "Find this cheaper" | Research tab populates with retailer results, prices, and deal badges |
| **Find alternatives** | "Find alternatives to this" | Research tab shows comparable products |
| **Sheets sync** | "Save these to a sheet" | *(Requires credentials.json)* Opens sync dialog, creates/updates a Google Sheet |

### Step 6: Verify Research Results

After saying "Research this" on a product:
1. Switch to the **Research** tab in the right panel
2. You should see retailer cards with prices, ratings, and deal indicators
3. The **best price** card is highlighted in green at the top
4. Links are clickable and open in your browser

### Troubleshooting

| Issue | Solution |
|---|---|
| No audio output | Check that your speakers/headphones are set as default audio device |
| "Connection failed" or "No API key found" | Open **File → Settings** and enter/test your Google AI Studio API key |
| Invalid API key | Click **Test Key** in Settings to verify your API key works |
| PyAudio install error | See PyAudio note in Step 1 above |
| Overlays on wrong monitor | Use the monitor dropdown to select the correct display |
| Sheets auth fails | Ensure `credentials.json` is in the project root and has correct OAuth scopes |
| Can't change API key | API key updates trigger automatic reconnection - wait for "Connected!" status |

---

## Building Standalone Executable

You can build GeminiShop as a standalone executable for easy distribution. See **[BUILD.md](BUILD.md)** for detailed instructions.

### Quick Build

```bash
# Install dependencies
pip install -r requirements.txt

# Build executable
build.bat

# Find the executable at:
# dist/GeminiShop/GeminiShop.exe
```

The built executable:
- ✅ Runs on any Windows PC without Python installed
- ✅ Includes all dependencies (PyQt6, google-genai, etc.)
- ✅ Stores API key securely in Windows Credential Manager
- ✅ Can be distributed as a simple ZIP file

**Note**: Users still need to set their own API key via Settings when they first run the app.

---

## Settings & Configuration

### API Key Management

- **File → Settings** (or Ctrl+,) opens the settings dialog
- **Test Key** button validates your API key against Google's servers
- **Show/Hide** toggles API key visibility
- Keys are stored securely in **Windows Credential Manager** (not in plaintext files)
- Changing the API key triggers an automatic reconnection

### Environment Variables (Legacy)

The app no longer requires a `.env` file. If you have one from a previous version, it will be ignored in favor of the Settings dialog. You can safely delete `.env`.

---

## Gemini Tools (8 total)

| Tool | Trigger | Purpose |
|---|---|---|
| `save_item` | "save this" | Extract and store product details from screen |
| `manage_session` | "start a telescope session" | Start/end/check shopping sessions, trigger Sheets sync |
| `list_items` | "what have I saved?" | List tracked items |
| `compare_items` | "compare 1 and 2" | Side-by-side product comparison |
| `remove_item` | "remove item 2" | Delete an item from the list |
| `research_product` | "research this" | Trigger ADK research across retailers |
| `find_alternatives` | "find alternatives" | Search for comparable products |
| `get_research_results` | "what did you find?" | Retrieve last research results |

Category-specific details (aperture for telescopes, mileage for cars, bedrooms for houses) are passed as a JSON string parameter to work around the Live API's no-arrays constraint.

## UI Features

- **Dark theme** (Catppuccin Mocha palette)
- **Three-tab interface**: Tracked Items, Google Sheets, Research
- **Live capture border** with blinking red dot on the tracked monitor
- **Processing spinner** overlay while saves are in progress
- **Green checkmark toast** when a product is saved
- **Floating save button** (draggable, always-on-top) on the tracked monitor
- **Monitor selector** with geometry-based matching (handles mss/Qt ordering differences)
- **Multi-monitor support** with border pulse on monitor switch
- **Research results panel** with retailer cards, best price highlight, and clickable links

## Key Technical Details

- **Model**: `gemini-2.5-flash-native-audio-preview-12-2025`
- **Research model**: `gemini-2.0-flash` via Google ADK with `google_search` tool
- **Dedup model**: `gemini-2.5-flash` (standard text API with JSON response schema)
- **Mic audio**: 16kHz PCM, sent via `audio=` parameter
- **Screen capture**: 1280x720 JPEG at ~1 FPS, sent via `media=` parameter
- **Button saves**: Embed a fresh screenshot directly in `send_client_content` to avoid stale context
- **Audio playback**: Pre-buffers 3 chunks to reduce initial stutter
- **Reconnection**: Up to 5 attempts with 2-second delay, automatic reconnect on API key change
- **Credentials**: API key and OAuth tokens stored securely in OS credential manager (keyring)

## File Structure

```
GeminiShoppingTracker/
  main.py              Entry point (QApplication + qasync event loop)
  session.py           Gemini Live API connection, send/receive loops
  audio.py             PyAudio mic/speaker with async queues
  screen.py            mss screen capture, JPEG encoding, monitor selection
  tools.py             8 Gemini tool definitions + dispatcher
  store.py             Item/Session dataclasses, CSV persistence
  signals.py           Qt signals for async-to-UI communication
  prompts.py           System prompt
  config.py            Constants (model, audio rates, screen resolution)
  adk_bridge.py        ADK Runner + research pipeline
  sheets_auth.py       OAuth 2.0 + keyring integration
  sheets_service.py    Google Sheets/Drive API operations
  requirements.txt     Dependencies
  GeminiShop.spec      PyInstaller build configuration
  build.bat            Build script for creating executable
  BUILD.md             Detailed build and distribution guide
  agents/
    __init__.py        Root agent export
    research_agent.py  ADK research agent (google_search)
  ui/
    main_window.py     Main window layout, dark theme, menu bar, overlay wiring
    settings_dialog.py API key management and configuration dialog
    item_list.py       Scrollable product cards
    session_panel.py   Category selector, monitor picker, session controls
    status_bar.py      Connection/mic/screen indicators
    sheets_panel.py    Google Sheets authentication and sync UI
    research_panel.py  Research results display with retailer cards
    overlay.py         Screen overlays (spinner, confirmation, border, save button)
    confirm_dialog.py  Confirmation and info dialogs
  data/sessions/       CSV files (one per shopping session, created at runtime)
```

## Dependencies

```
google-genai>=1.0.0
google-adk>=1.0.0
PyQt6>=6.6.0
qasync>=0.27.0
pyaudio>=0.2.14
mss>=9.0.0
Pillow>=10.0.0
python-dotenv>=1.0.0
google-auth-oauthlib>=1.2.0
google-api-python-client>=2.100.0
keyring>=25.0.0
pyinstaller>=6.0.0  # For building executables
```

## License

Hackathon project.
