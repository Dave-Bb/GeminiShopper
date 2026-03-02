# GeminiShop - AI Shopping Tracker

A voice-first AI shopping assistant that watches your screen while you browse shopping websites and tracks products on command. Built for the **Google Gemini Live Agent Challenge** (Live Agents category).

## What It Does

- **Sees your screen** via real-time screen capture (~1 FPS)
- **Hears your voice** via microphone streaming
- **Speaks back** with natural audio responses
- **Extracts product details** (name, price, URL, specs) from whatever's on screen
- **Tracks items** in a sidebar list with category-specific details
- **Compares products** side-by-side on voice command
- **Manages shopping sessions** organized by category (telescopes, cars, houses, electronics, flights, furniture)

## Demo Commands

| Say this... | What happens |
|---|---|
| "Save this" / "Track this" | Extracts product details from screen and adds to list |
| "What have I saved?" | Lists all tracked items |
| "Compare 1 and 2" | Compares two saved items with an opinionated summary |
| "Remove item 3" | Removes an item from the list |
| "Start a telescope session" | Creates a new session with telescope-specific field tracking |

## Architecture

```
Desktop App (Python)              Gemini Live API (WebSocket)
  PyQt6 UI (sidebar)
  mss (screen capture)  --------->  Sees your screen
  PyAudio (mic)         --------->  Hears your voice
  PyAudio (speaker)     <---------  Speaks back
  Tool Handler          <---------  Calls save_item, compare, etc.
  DataStore (CSV)
```

No cloud backend needed. The Gemini Live API handles voice understanding, screen analysis, and tool orchestration entirely over WebSocket.

## Setup

### Prerequisites

- Python 3.11+
- A Google AI Studio API key ([get one here](https://aistudio.google.com/apikey))
- A microphone and speakers

### Install

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### Configure

Copy `.env.example` to `.env` and add your API key:

```
GOOGLE_API_KEY=your-key-here
```

### Run

```bash
python main.py
```

## File Structure

```
GeminiShoppingTracker/
  main.py              Entry point (QApplication + qasync event loop)
  session.py           Gemini Live API connection, send/receive loops
  audio.py             PyAudio mic/speaker with async queues
  screen.py            mss screen capture, JPEG encoding, monitor selection
  tools.py             5 Gemini tool definitions + dispatcher
  store.py             Item/Session dataclasses, CSV persistence
  signals.py           Qt signals for async-to-UI communication
  prompts.py           System prompt (iterated frequently)
  config.py            Constants (model, audio rates, screen resolution)
  requirements.txt     Dependencies
  .env.example         API key template
  ui/
    main_window.py     Main window layout, dark theme, overlay wiring
    item_list.py       Scrollable product cards
    session_panel.py   Category selector, monitor picker, session controls
    status_bar.py      Connection/mic/screen indicators, save button
    overlay.py         Screen overlays (processing spinner, save confirmation,
                       live capture border, floating save button, monitor pulse)
  data/sessions/       CSV files (one per shopping session, created at runtime)
```

## Gemini Tools (5 max for Live API)

| Tool | Trigger | Purpose |
|---|---|---|
| `save_item` | "save this" | Extract and store product details from screen |
| `manage_session` | "start a telescope session" | Start/end/check shopping sessions |
| `list_items` | "what have I saved?" | List tracked items |
| `compare_items` | "compare 1 and 2" | Side-by-side product comparison |
| `remove_item` | "remove item 2" | Delete an item from the list |

Category-specific details (aperture for telescopes, mileage for cars, bedrooms for houses) are passed as a JSON string parameter to work around the Live API's no-arrays constraint.

## UI Features

- **Dark theme** (Catppuccin Mocha palette)
- **Live capture border** with blinking red dot on the tracked monitor
- **Processing spinner** overlay while saves are in progress
- **Green checkmark toast** when a product is saved
- **Floating save button** (draggable, always-on-top) on the tracked monitor
- **Monitor selector** with geometry-based matching (handles mss/Qt ordering differences)
- **Multi-monitor support** with border pulse on monitor switch

## Key Technical Details

- **Model**: `gemini-2.5-flash-native-audio-preview-12-2025`
- **Mic audio**: 16kHz PCM, sent via `audio=` parameter
- **Screen capture**: 1280x720 JPEG at ~1 FPS, sent via `media=` parameter
- **Button saves**: Embed a fresh screenshot directly in the `send_client_content` turn to avoid stale context
- **Audio playback**: Pre-buffers 3 chunks to reduce initial stutter
- **Reconnection**: Up to 5 attempts with 2-second delay

## Dependencies

```
google-genai>=1.0.0
PyQt6>=6.6.0
qasync>=0.27.0
pyaudio>=0.2.14
mss>=9.0.0
Pillow>=10.0.0
python-dotenv>=1.0.0
```

## License

Hackathon project.
