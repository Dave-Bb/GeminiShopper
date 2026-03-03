"""Audio capture and playback via PyAudio."""

import asyncio
import pyaudio
from config import MIC_RATE, SPEAKER_RATE, CHANNELS, CHUNK_SIZE


class AudioManager:
    def __init__(self):
        self.pya = pyaudio.PyAudio()
        self.mic_queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=50)
        self.speaker_queue: asyncio.Queue[bytes] = asyncio.Queue()
        self._mic_stream = None
        self._speaker_stream = None
        self._running = False
        self.muted = False

    def start(self):
        """Open mic and speaker streams. Safe to call multiple times."""
        if self._running:
            return
        mic_info = self.pya.get_default_input_device_info()
        self._mic_stream = self.pya.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=MIC_RATE,
            input=True,
            input_device_index=mic_info["index"],
            frames_per_buffer=CHUNK_SIZE,
        )
        self._speaker_stream = self.pya.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=SPEAKER_RATE,
            output=True,
        )
        self._running = True

    def stop(self):
        """Close audio streams."""
        self._running = False
        try:
            if self._mic_stream:
                self._mic_stream.stop_stream()
                self._mic_stream.close()
                self._mic_stream = None
            if self._speaker_stream:
                self._speaker_stream.stop_stream()
                self._speaker_stream.close()
                self._speaker_stream = None
            self.pya.terminate()
        except Exception:
            pass

    async def capture_mic(self):
        """Continuously read mic data into the queue."""
        while self._running:
            data = await asyncio.to_thread(
                self._mic_stream.read, CHUNK_SIZE, exception_on_overflow=False
            )
            if self.muted:
                continue
            if self.mic_queue.full():
                try:
                    self.mic_queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            await self.mic_queue.put(data)

    async def play_speaker(self):
        """Continuously play audio chunks from the speaker queue.

        Pre-buffers a few chunks before starting playback to reduce
        initial stutter caused by variable network latency.
        """
        PRE_BUFFER = 3  # wait for N chunks before starting playback
        while self._running:
            # Wait for first chunk
            chunk = await self.speaker_queue.get()
            # Buffer a few more chunks if available
            chunks = [chunk]
            for _ in range(PRE_BUFFER - 1):
                try:
                    await asyncio.sleep(0.02)
                    extra = self.speaker_queue.get_nowait()
                    chunks.append(extra)
                except asyncio.QueueEmpty:
                    break
            # Play buffered chunks
            combined = b"".join(chunks)
            await asyncio.to_thread(self._speaker_stream.write, combined)
            # Then stream the rest normally
            while not self.speaker_queue.empty():
                try:
                    chunk = self.speaker_queue.get_nowait()
                    await asyncio.to_thread(self._speaker_stream.write, chunk)
                except asyncio.QueueEmpty:
                    break

    def queue_audio(self, data: bytes):
        """Add audio data to the speaker playback queue."""
        self.speaker_queue.put_nowait(data)

    def clear_playback(self):
        """Clear the speaker queue (e.g. on interruption)."""
        while not self.speaker_queue.empty():
            try:
                self.speaker_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

    def clear_mic(self):
        """Clear the mic queue of stale audio data."""
        while not self.mic_queue.empty():
            try:
                self.mic_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

    def flush_mic_stream(self):
        """Flush OS-level mic buffer by stopping and restarting the stream.

        Prevents stale buffered audio from being sent after a reconnect.
        """
        if self._mic_stream and self._running:
            try:
                self._mic_stream.stop_stream()
                self._mic_stream.start_stream()
            except Exception:
                pass

    def toggle_mute(self) -> bool:
        """Toggle mic mute. Returns new muted state."""
        self.muted = not self.muted
        return self.muted
