"""Screen capture via mss."""

import asyncio
import io
import mss
from PIL import Image
from config import SCREEN_WIDTH, SCREEN_HEIGHT, JPEG_QUALITY, SCREEN_FPS


class ScreenCapture:
    def __init__(self, monitor_index: int = 1):
        self.monitor_index = monitor_index
        self.paused = False

    def get_monitor_list(self) -> list[str]:
        """Return a list of monitor descriptions (for UI dropdown)."""
        with mss.mss() as sct:
            monitors = []
            for i, m in enumerate(sct.monitors):
                if i == 0:
                    continue  # skip the virtual "all monitors" entry
                monitors.append(f"Monitor {i} ({m['width']}x{m['height']})")
            return monitors

    def set_monitor(self, index: int):
        """Switch to a different monitor (1-based, matching mss convention)."""
        self.monitor_index = index

    def capture(self) -> bytes:
        """Grab the screen, resize, and return JPEG bytes."""
        with mss.mss() as sct:
            monitor = sct.monitors[self.monitor_index]
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            img.thumbnail((SCREEN_WIDTH, SCREEN_HEIGHT))

            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=JPEG_QUALITY)
            return buffer.getvalue()

    async def send_loop(self, session):
        """Send screenshots to the Gemini Live session at ~1 FPS."""
        while True:
            if not self.paused:
                jpeg_bytes = await asyncio.to_thread(self.capture)
                await session.send_realtime_input(
                    media={"data": jpeg_bytes, "mime_type": "image/jpeg"}
                )
            await asyncio.sleep(1.0 / SCREEN_FPS)

    def toggle_pause(self) -> bool:
        """Toggle screen sharing pause. Returns new paused state."""
        self.paused = not self.paused
        return self.paused
