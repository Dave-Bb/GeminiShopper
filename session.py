"""Gemini Live API session manager."""

import asyncio
import traceback

from google import genai
from google.genai import types
import keyring

from config import MODEL, RECONNECT_ATTEMPTS, RECONNECT_DELAY
from prompts import SYSTEM_PROMPT
from tools import ALL_TOOLS, handle_tool_call
from audio import AudioManager
from screen import ScreenCapture
from store import DataStore
from signals import AppSignals


class GeminiSession:
    def __init__(self, store: DataStore, signals: AppSignals):
        self.store = store
        self.signals = signals
        self.audio = AudioManager()
        self.screen = ScreenCapture()
        self.session = None
        self.adk_bridge = None  # set by main.py after construction
        self._model_turn_active = False
        self._running = True
        self._reconnect_requested = False

        # Load API key from keyring
        api_key = self._load_api_key()
        if not api_key:
            raise ValueError(
                "No API key found. Please set your API key in Settings.\n"
                "Get an API key from: https://aistudio.google.com/app/apikey"
            )
        self.client = genai.Client(api_key=api_key)

    def _load_api_key(self):
        """Load API key from keyring storage."""
        try:
            return keyring.get_password("GeminiShop", "google_api_key")
        except Exception as e:
            print(f"[SESSION] Failed to load API key from keyring: {e}")
            return None

    def update_api_key(self, new_api_key: str):
        """Update the API key and trigger reconnection."""
        try:
            self.client = genai.Client(api_key=new_api_key)
            self._reconnect_requested = True
            # Stop current session to trigger reconnect
            if self.session:
                self.session = None
            print("[SESSION] API key updated, reconnecting...")
        except Exception as e:
            print(f"[SESSION] Failed to update API key: {e}")
            raise

    async def start(self):
        """Connect to Gemini and run all loops. Reconnects on failure."""
        self.audio.start()

        while self._running:
            for attempt in range(RECONNECT_ATTEMPTS):
                if not self._running:
                    break
                try:
                    self.signals.status_message.emit(
                        f"Connecting to Gemini... (attempt {attempt + 1})"
                    )
                    config = {
                        "response_modalities": ["AUDIO"],
                        "system_instruction": SYSTEM_PROMPT,
                        "tools": ALL_TOOLS,
                    }
                    async with self.client.aio.live.connect(
                        model=MODEL, config=config
                    ) as session:
                        self.session = session
                        self._reconnect_requested = False
                        self.signals.connection_changed.emit(True)
                        self.signals.status_message.emit("Connected!")
                        print("[SESSION] Connected to Gemini Live API")

                        # Send initial screenshot so Gemini can see what's on screen
                        try:
                            jpeg_bytes = await asyncio.to_thread(self.screen.capture)
                            await session.send_realtime_input(
                                media={"data": jpeg_bytes, "mime_type": "image/jpeg"}
                            )
                            print("[SESSION] Sent initial screen frame")
                        except Exception as e:
                            print(f"[SESSION] Failed to send initial frame: {e}")

                        # Send a kick message to make Gemini speak first
                        await session.send_client_content(
                            turns=[{"role": "user", "parts": [{"text":
                                "Session started. The user just opened GeminiShop. "
                                "Greet them briefly and let them know you can see their screen "
                                "and they can start browsing products. Keep it short and friendly."
                            }]}],
                            turn_complete=True,
                        )
                        print("[SESSION] Sent kick message")

                        await asyncio.gather(
                            self._send_mic_loop(),
                            self._send_screen_loop(),
                            self._receive_loop(),
                            self.audio.capture_mic(),
                            self.audio.play_speaker(),
                        )
                except Exception as e:
                    self.signals.connection_changed.emit(False)
                    print(f"[SESSION] Disconnected: {e}")
                    traceback.print_exc()
                    if self._running and attempt < RECONNECT_ATTEMPTS - 1:
                        self.signals.status_message.emit(
                            f"Disconnected. Retrying in {RECONNECT_DELAY}s..."
                        )
                        self.audio.clear_playback()
                        self.audio.clear_mic()
                        self.audio.flush_mic_stream()
                        await asyncio.sleep(RECONNECT_DELAY)
                    else:
                        self.signals.status_message.emit("Connection failed. Check Settings.")
                        break

            # If reconnect was requested (e.g., API key changed), loop again
            if self._reconnect_requested and self._running:
                print("[SESSION] Reconnecting with new API key...")
                self.audio.clear_playback()
                self.audio.clear_mic()
                self.audio.flush_mic_stream()
                await asyncio.sleep(1)
                continue
            else:
                break

        self.audio.stop()

    async def _send_mic_loop(self):
        """Stream microphone audio to Gemini."""
        while self._running:
            data = await self.audio.mic_queue.get()
            try:
                await self.session.send_realtime_input(
                    audio={"data": data, "mime_type": "audio/pcm"}
                )
            except Exception:
                break

    async def _send_screen_loop(self):
        """Stream screenshots to Gemini."""
        await self.screen.send_loop(self.session)

    async def _receive_loop(self):
        """Process all incoming messages from Gemini."""
        print("[SESSION] Starting receive loop...")
        while self._running:
            try:
                turn = self.session.receive()
                async for response in turn:
                    # Audio data from model speech
                    if response.server_content and response.server_content.model_turn:
                        self._model_turn_active = True
                        for part in response.server_content.model_turn.parts:
                            if part.inline_data and isinstance(part.inline_data.data, bytes):
                                self.audio.queue_audio(part.inline_data.data)
                            elif part.text:
                                print(f"[SESSION] Text: {part.text[:80]}")

                    # Turn complete
                    if response.server_content and response.server_content.turn_complete:
                        self._model_turn_active = False
                        print("[SESSION] Turn complete")

                    # Interrupted
                    if response.server_content and response.server_content.interrupted:
                        self._model_turn_active = False
                        self.audio.clear_playback()
                        print("[SESSION] Interrupted")

                    # Tool calls
                    if response.tool_call:
                        for fc in response.tool_call.function_calls:
                            print(f"[TOOL] {fc.name}({fc.args})")
                            result = await handle_tool_call(
                                fc.name, fc.args, self.store, self.signals,
                                self.adk_bridge
                            )
                            print(f"[TOOL] Result: {result}")
                            await self.session.send_tool_response(
                                function_responses=[
                                    types.FunctionResponse(
                                        id=fc.id,
                                        name=fc.name,
                                        response={"result": result},
                                    )
                                ]
                            )
            except Exception as e:
                print(f"[SESSION] Receive error: {e}")
                break

    async def request_save(self):
        """Inject a save command into the live session (triggered by UI button).

        Embeds a fresh screenshot directly in the client content turn so the
        model is forced to look at THIS exact frame, not stale stream context.
        """
        if self.session and not self._model_turn_active:
            try:
                jpeg_bytes = await asyncio.to_thread(self.screen.capture)
                await self.session.send_client_content(
                    turns=[{"role": "user", "parts": [
                        {"inline_data": {"data": jpeg_bytes, "mime_type": "image/jpeg"}},
                        {"text":
                            "The user clicked Save. Look at the attached screenshot and save "
                            "the product shown by calling save_item."
                        },
                    ]}],
                    turn_complete=True,
                )
                print("[SESSION] Save requested via button (with embedded screenshot)")
            except Exception as e:
                print(f"[SESSION] Failed to send save request: {e}")

    def stop(self):
        """Signal all loops to stop."""
        self._running = False
