"""Qt signals for async-to-UI communication."""

from PyQt6.QtCore import QObject, pyqtSignal


class AppSignals(QObject):
    """Signals emitted by the async backend, consumed by the UI."""
    item_added = pyqtSignal(object)        # emits Item dataclass
    item_removed = pyqtSignal(int)          # emits item id
    items_cleared = pyqtSignal()            # emitted when session ends
    session_started = pyqtSignal(str, str)  # category, name
    session_ended = pyqtSignal(str)         # summary text
    connection_changed = pyqtSignal(bool)   # connected/disconnected
    status_message = pyqtSignal(str)        # generic status text
    monitor_changed = pyqtSignal(int)       # new monitor index
    show_save_confirmation = pyqtSignal(str)  # flash green checkmark with product name
    save_processing = pyqtSignal()              # spinner: save is in progress
    sheets_sync_requested = pyqtSignal()         # voice: "save to sheet"

    # Research signals (ADK integration)
    research_started = pyqtSignal(str)             # query string — show loading UI
    research_complete = pyqtSignal(object)         # ResearchResults dataclass
    research_error = pyqtSignal(str)               # error message string
