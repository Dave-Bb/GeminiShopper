"""Main application window."""

import asyncio

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
    QApplication,
)
from PyQt6.QtCore import Qt

from signals import AppSignals
from store import DataStore
from ui.item_list import ItemListWidget
from ui.session_panel import SessionPanel
from ui.status_bar import StatusPanel
from ui.overlay import (
    MonitorPulseOverlay, ProcessingOverlay, SaveConfirmationOverlay,
    FloatingSaveButton, LiveCaptureBorder, mss_index_to_qscreen,
)


DARK_STYLESHEET = """
QMainWindow {
    background-color: #1e1e2e;
}
"""


class MainWindow(QMainWindow):
    def __init__(self, signals: AppSignals, store: DataStore, parent=None):
        super().__init__(parent)
        self.signals = signals
        self.store = store
        self._item_count = 0
        self._mss_index = 1  # current mss monitor index (1-based)
        self._gemini_session = None

        self.setWindowTitle("GeminiShop - AI Shopping Tracker")
        self.setMinimumSize(900, 600)
        self.resize(1000, 650)
        self.setStyleSheet(DARK_STYLESHEET)

        # Overlays (created once, reused)
        self._monitor_pulse = MonitorPulseOverlay()
        self._processing = ProcessingOverlay()
        self._save_confirm = SaveConfirmationOverlay()
        self._floating_save = FloatingSaveButton()
        self._live_border = LiveCaptureBorder()

        self._build_ui()
        self._connect_signals()

    def _get_tracked_screen(self):
        """Get the QScreen for the current mss monitor by matching geometry."""
        return mss_index_to_qscreen(self._mss_index)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Left panel (session + status) ---
        left_panel = QWidget()
        left_panel.setFixedWidth(220)
        left_panel.setStyleSheet("background-color: #181825;")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.session_panel = SessionPanel()
        self.status_panel = StatusPanel()

        left_layout.addWidget(self.session_panel)
        left_layout.addStretch()
        left_layout.addWidget(self.status_panel)

        main_layout.addWidget(left_panel)

        # --- Divider ---
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.VLine)
        divider.setStyleSheet("color: #313244;")
        main_layout.addWidget(divider)

        # --- Right panel (item list + hint bar) ---
        right_panel = QWidget()
        right_panel.setStyleSheet("background-color: #1e1e2e;")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        self.item_list = ItemListWidget()
        right_layout.addWidget(self.item_list, 1)

        # Hint bar at bottom
        hint = QLabel(
            '  Say "save this" to track a product  |  '
            '"compare 1 and 2"  |  '
            '"what have I saved?"  |  '
            '"remove item 1"'
        )
        hint.setStyleSheet(
            "background-color: #181825; color: #6c7086; "
            "font-size: 11px; padding: 8px 12px;"
        )
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(hint)

        main_layout.addWidget(right_panel, 1)

    def _connect_signals(self):
        """Wire backend signals to UI updates."""
        self.signals.item_added.connect(self._on_item_added)
        self.signals.item_removed.connect(self._on_item_removed)
        self.signals.session_started.connect(self._on_session_started)
        self.signals.session_ended.connect(self._on_session_ended)
        self.signals.items_cleared.connect(self._on_items_cleared)
        self.signals.connection_changed.connect(self._on_connection_changed)
        self.signals.status_message.connect(self.status_panel.set_status_message)
        self.signals.show_save_confirmation.connect(
            lambda name: self._flash_save_confirmation(name)
        )
        self.signals.save_processing.connect(self._show_processing)

    def _on_item_added(self, item):
        self.item_list.add_item(item)
        self._item_count += 1
        self.session_panel.update_item_count(self._item_count)
        self._processing.dismiss()
        self._flash_save_confirmation(item.name)

    def _on_item_removed(self, item_id):
        self.item_list.remove_item(item_id)
        self._item_count = max(0, self._item_count - 1)
        self.session_panel.update_item_count(self._item_count)

    def _on_session_started(self, category, name):
        self.session_panel.update_session(category, name)
        self.item_list.clear_all()
        self._item_count = 0

    def _on_session_ended(self, summary):
        self.session_panel.clear_session()

    def _on_items_cleared(self):
        self.item_list.clear_all()
        self._item_count = 0

    def _on_connection_changed(self, connected: bool):
        """Show/hide live capture border based on connection state."""
        self.status_panel.set_connected(connected)
        if connected:
            screen = self._get_tracked_screen()
            self._live_border.show_on_screen(screen)
        else:
            self._live_border.dismiss()

    def _show_processing(self):
        """Show spinning 'Processing...' overlay on the tracked monitor."""
        screen = self._get_tracked_screen()
        self._processing.show_on_screen(screen)

    def _flash_save_confirmation(self, product_name: str = ""):
        """Show green checkmark overlay on the tracked monitor."""
        self._processing.dismiss()
        screen = self._get_tracked_screen()
        self._save_confirm.flash_on_screen(screen, product_name)

    def _on_monitor_changed(self, mss_index: int):
        """Handle monitor selection — match mss monitor to QScreen by geometry."""
        self._mss_index = mss_index
        screen = self._get_tracked_screen()
        self._monitor_pulse.flash_on_monitor(screen)
        self._floating_save.place_on_screen(screen)
        self._live_border.show_on_screen(screen)

    def connect_session(self, gemini_session):
        """Wire UI buttons to the Gemini session controls."""
        self._gemini_session = gemini_session

        self.status_panel.mute_btn.clicked.connect(
            lambda: self.status_panel.set_mic_muted(
                gemini_session.audio.toggle_mute()
            )
        )
        self.status_panel.pause_btn.clicked.connect(
            lambda: self._toggle_screen_pause(gemini_session)
        )

        # Save buttons (sidebar + floating)
        self.status_panel.save_clicked.connect(self._on_save_clicked)
        self._floating_save.save_clicked.connect(self._on_save_clicked)

        # Place the floating button on the initial monitor
        screen = self._get_tracked_screen()
        self._floating_save.place_on_screen(screen)

        # Monitor selection
        self.session_panel.monitor_changed.connect(
            lambda idx: self._switch_monitor(gemini_session, idx)
        )

        # UI-initiated session management
        self.session_panel.new_session_requested.connect(
            lambda cat, name: self._start_session_from_ui(cat, name)
        )
        self.session_panel.end_session_requested.connect(
            lambda: self._end_session_from_ui()
        )

    def _toggle_screen_pause(self, gemini_session):
        """Toggle screen capture pause and show/hide live border."""
        paused = gemini_session.screen.toggle_pause()
        self.status_panel.set_screen_paused(paused)
        if paused:
            self._live_border.dismiss()
        else:
            screen = self._get_tracked_screen()
            self._live_border.show_on_screen(screen)

    def _switch_monitor(self, gemini_session, mss_index: int):
        """Switch screen capture to a different monitor."""
        gemini_session.screen.set_monitor(mss_index)
        self._on_monitor_changed(mss_index)
        self.signals.status_message.emit(f"Switched to Monitor {mss_index}")

    def _on_save_clicked(self):
        """Handle Save Product button click — schedule async save request."""
        if self._gemini_session:
            self._show_processing()
            asyncio.ensure_future(self._gemini_session.request_save())

    def _start_session_from_ui(self, category: str, name: str):
        result = self.store.start_session(category, name)
        self.signals.session_started.emit(category, name or category)
        self.signals.status_message.emit(result)

    def _end_session_from_ui(self):
        result = self.store.end_session()
        self.signals.session_ended.emit(result)
        self.signals.status_message.emit(result)
