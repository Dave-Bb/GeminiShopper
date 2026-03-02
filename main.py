"""GeminiShop - AI Shopping Tracker entry point."""

import sys
import asyncio

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from qasync import QEventLoop

from signals import AppSignals
from store import DataStore
from session import GeminiSession
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GeminiShop")

    # Set up qasync event loop (runs both Qt and asyncio)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Create shared objects
    signals = AppSignals()
    store = DataStore()
    gemini_session = GeminiSession(store, signals)

    # Create and show UI
    window = MainWindow(signals, store)
    window.connect_session(gemini_session)
    window.show()

    # Start the Gemini session as an async task
    loop.create_task(gemini_session.start())

    # Run the combined event loop
    with loop:
        try:
            loop.run_forever()
        except KeyboardInterrupt:
            pass
        finally:
            gemini_session.stop()


if __name__ == "__main__":
    main()
