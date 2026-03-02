"""GeminiShop configuration constants."""

# Gemini model
MODEL = "gemini-2.5-flash-native-audio-preview-12-2025"

# Audio settings
MIC_RATE = 16000       # Gemini expects 16kHz input
SPEAKER_RATE = 24000   # Gemini outputs 24kHz audio
AUDIO_FORMAT_WIDTH = 2  # 16-bit = 2 bytes
CHANNELS = 1
CHUNK_SIZE = 1024

# Screen capture
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
JPEG_QUALITY = 80
SCREEN_FPS = 1.0  # screenshots per second

# Data storage
DATA_DIR = "data/sessions"

# Reconnection
RECONNECT_ATTEMPTS = 5
RECONNECT_DELAY = 2.0

# Categories
CATEGORIES = [
    "general",
    "telescopes",
    "cars",
    "houses",
    "electronics",
    "flights",
    "furniture",
]
