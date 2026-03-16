"""GeminiShop - AI Shopping Tracker entry point."""

import sys
import asyncio
from dotenv import load_dotenv

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from qasync import QEventLoop

from signals import AppSignals
from store import DataStore
from session import GeminiSession
from sheets_auth import SheetsAuth
from sheets_service import SheetsService
from ui.main_window import MainWindow
from ui.settings_dialog import SettingsDialog
from adk_bridge import ADKBridge


def main():
    # Load environment variables from .env file FIRST
    load_dotenv()

    app = QApplication(sys.argv)
    app.setApplicationName("GeminiShop")

    # Set up qasync event loop (runs both Qt and asyncio)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # Create shared objects
    signals = AppSignals()
    store = DataStore()

    # Try to create Gemini session - may fail if no API key
    gemini_session = None
    try:
        gemini_session = GeminiSession(store, signals)
    except ValueError as e:
        # No API key found - show settings dialog
        QMessageBox.information(
            None,
            "Welcome to GeminiShop",
            "Welcome to GeminiShop!\n\n"
            "To get started, you'll need to set your Google AI Studio API key.\n\n"
            "Click OK to open Settings."
        )

        # Show settings dialog
        settings_dialog = SettingsDialog()
        if settings_dialog.exec():
            # Try again to create session with new key
            try:
                gemini_session = GeminiSession(store, signals)
            except ValueError:
                QMessageBox.critical(
                    None,
                    "Error",
                    "No valid API key was set. The application will now exit.\n\n"
                    "Please restart and set your API key in Settings."
                )
                sys.exit(1)
        else:
            QMessageBox.warning(
                None,
                "Setup Incomplete",
                "API key is required to use GeminiShop.\n\n"
                "The application will now exit."
            )
            sys.exit(0)

    # ADK research bridge
    adk_bridge = ADKBridge(signals)
    gemini_session.adk_bridge = adk_bridge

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
