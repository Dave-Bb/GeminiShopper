"""GeminiShop - AI Shopping Tracker entry point."""

import sys
import asyncio

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from qasync import QEventLoop

from signals import AppSignals
from store import DataStore
from session import GeminiSession
from sheets_auth import SheetsAuth
from sheets_service import SheetsService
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

    # Google Sheets auth + service
    sheets_auth = SheetsAuth()
    sheets_auth.load_from_keyring()  # silently restore previous session
    sheets_service = SheetsService(sheets_auth)

    # Create and show UI
    window = MainWindow(signals, store, sheets_auth, sheets_service)
    window.connect_session(gemini_session)
    window.show()

    # If already authenticated from a previous session, fetch email
    if sheets_auth.is_authenticated:
        loop.create_task(sheets_service.fetch_user_email())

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
            sheets_auth.shutdown()  # kill OAuth server if mid-auth


if __name__ == "__main__":
    main()
