"""Main application window."""

import asyncio
import os

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
    QApplication, QTabWidget,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction

from signals import AppSignals
from store import DataStore
from sheets_auth import SheetsAuth
from sheets_service import SheetsService
from ui.item_list import ItemListWidget
from ui.session_panel import SessionPanel
from ui.status_bar import StatusPanel
from ui.sheets_panel import SheetsPanel
from ui.research_panel import ResearchPanel
from ui.settings_dialog import SettingsDialog
from ui.confirm_dialog import (
    confirm_sync, confirm_create_sheet, confirm_sign_out,
    confirm_sync_all_no_dedup, show_sync_result, show_error,
    ask_sheet_name,
)
from ui.overlay import (
    MonitorPulseOverlay, ProcessingOverlay, SaveConfirmationOverlay,
    FloatingSaveButton, LiveCaptureBorder, mss_index_to_qscreen,
)
from ui.styles import MAIN_STYLESHEET, COLORS


class MainWindow(QMainWindow):
    def __init__(
        self,
        signals: AppSignals,
        store: DataStore,
        sheets_auth: SheetsAuth,
        sheets_service: SheetsService,
        parent=None,
    ):
        super().__init__(parent)
        self.signals = signals
        self.store = store
        self.sheets_auth = sheets_auth
        self.sheets_service = sheets_service
        self._item_count = 0
        self._mss_index = 1  # current mss monitor index (1-based)
        self._gemini_session = None

        self.setWindowTitle("GeminiShop - AI Shopping Tracker")
        self.setMinimumSize(900, 600)
        self.resize(1000, 650)
        self.setStyleSheet(MAIN_STYLESHEET)

        # Overlays (created once, reused)
        self._monitor_pulse = MonitorPulseOverlay()
        self._processing = ProcessingOverlay()
        self._save_confirm = SaveConfirmationOverlay()
        self._floating_save = FloatingSaveButton()
        self._live_border = LiveCaptureBorder()

        self._build_menu_bar()
        self._build_ui()
        self._connect_signals()

    def _get_tracked_screen(self):
        """Get the QScreen for the current mss monitor by matching geometry."""
        return mss_index_to_qscreen(self._mss_index)

    def _build_menu_bar(self):
        """Create the application menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        settings_action = QAction("&Settings", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self._show_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Left panel (session + status) ---
        left_panel = QWidget()
        left_panel.setFixedWidth(220)
        left_panel.setStyleSheet(f"background-color: {COLORS['mantle']};")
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
        divider.setStyleSheet(f"color: {COLORS['surface0']};")
        main_layout.addWidget(divider)

        # --- Right panel (tabbed: items + sheets) ---
        right_panel = QWidget()
        right_panel.setStyleSheet(f"background-color: {COLORS['base']};")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Tab widget (uses global stylesheet)
        self.tab_widget = QTabWidget()

        self.item_list = ItemListWidget()
        self.sheets_panel = SheetsPanel(self.sheets_auth, self.sheets_service)

        self.research_panel = ResearchPanel()

        self.tab_widget.addTab(self.item_list, "Tracked Items")
        self.tab_widget.addTab(self.sheets_panel, "Google Sheets")
        self.tab_widget.addTab(self.research_panel, "Research")

        right_layout.addWidget(self.tab_widget, 1)

        # Hint bar at bottom
        hint = QLabel(
            '  Say "save this" to track a product  |  '
            '"compare 1 and 2"  |  '
            '"research this"  |  '
            '"sync to sheets"'
        )
        hint.setStyleSheet(
            f"background-color: {COLORS['mantle']}; color: {COLORS['overlay0']}; "
            "font-size: 11px; padding: 8px 12px; border-top: 1px solid " + COLORS['surface0'] + ";"
        )
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(hint)

        main_layout.addWidget(right_panel, 1)

    def _connect_signals(self):
        """Wire backend signals to UI updates."""
        # Existing signals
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

        # Research signals
        self.signals.research_started.connect(self._on_research_started)
        self.signals.research_complete.connect(self._on_research_complete)
        self.signals.research_error.connect(self._on_research_error)

        # Sheets voice trigger
        self.signals.sheets_sync_requested.connect(self._on_sheets_sync_voice)

        # Sheets panel signals
        self.sheets_panel.sign_in_clicked.connect(
            lambda: asyncio.ensure_future(self._on_sheets_sign_in())
        )
        self.sheets_panel.sign_out_clicked.connect(self._on_sheets_sign_out)
        self.sheets_panel.browse_clicked.connect(
            lambda q: asyncio.ensure_future(self._on_sheets_browse(q))
        )
        self.sheets_panel.use_selected_clicked.connect(
            self._on_sheets_use_selected
        )
        self.sheets_panel.create_sheet_clicked.connect(
            lambda: asyncio.ensure_future(self._on_sheets_create())
        )
        self.sheets_panel.sync_clicked.connect(
            lambda: asyncio.ensure_future(self._on_sync_clicked())
        )
        self.sheets_panel.change_sheet_clicked.connect(
            self._on_sheets_change
        )

    # ------------------------------------------------------------------
    # Existing item/session handlers
    # ------------------------------------------------------------------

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
        self.status_panel.set_connected(connected)
        if connected:
            screen = self._get_tracked_screen()
            self._live_border.show_on_screen(screen)
        else:
            self._live_border.dismiss()

    def _show_processing(self):
        screen = self._get_tracked_screen()
        self._processing.show_on_screen(screen)

    def _flash_save_confirmation(self, product_name: str = ""):
        self._processing.dismiss()
        screen = self._get_tracked_screen()
        self._save_confirm.flash_on_screen(screen, product_name)

    def _on_monitor_changed(self, mss_index: int):
        self._mss_index = mss_index
        screen = self._get_tracked_screen()
        self._monitor_pulse.flash_on_monitor(screen)
        self._floating_save.place_on_screen(screen)
        self._live_border.show_on_screen(screen)

    # ------------------------------------------------------------------
    # Research handlers
    # ------------------------------------------------------------------

    def _on_research_started(self, query: str):
        """Switch to Research tab and show loading state."""
        self.tab_widget.setCurrentIndex(2)
        self.research_panel.show_loading(query)

    def _on_research_complete(self, results):
        """Display research results in the Research tab."""
        self.research_panel.show_results(results)

    def _on_research_error(self, error_message: str):
        """Show error in the Research tab."""
        self.research_panel.show_error(error_message)

    # ------------------------------------------------------------------
    # Session / save wiring (existing)
    # ------------------------------------------------------------------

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

    def _show_settings(self):
        """Show the settings dialog."""
        dialog = SettingsDialog(self)
        dialog.api_key_changed.connect(self._on_api_key_changed)
        dialog.exec()

    def _on_api_key_changed(self, new_api_key: str):
        """Handle API key change - update session and reconnect."""
        if self._gemini_session:
            try:
                self._gemini_session.update_api_key(new_api_key)
                # Also update ADK bridge if it exists
                if self._gemini_session.adk_bridge:
                    self._gemini_session.adk_bridge.update_api_key(new_api_key)
                self.signals.status_message.emit("API key updated - reconnecting...")
            except Exception as e:
                show_error(
                    self,
                    "API Key Update Failed",
                    f"Failed to update API key: {e}\n\n"
                    "The application will continue with the previous key."
                )
        self.session_panel.end_session_requested.connect(
            lambda: self._end_session_from_ui()
        )

    def _toggle_screen_pause(self, gemini_session):
        paused = gemini_session.screen.toggle_pause()
        self.status_panel.set_screen_paused(paused)
        if paused:
            self._live_border.dismiss()
        else:
            screen = self._get_tracked_screen()
            self._live_border.show_on_screen(screen)

    def _switch_monitor(self, gemini_session, mss_index: int):
        gemini_session.screen.set_monitor(mss_index)
        self._on_monitor_changed(mss_index)
        self.signals.status_message.emit(f"Switched to Monitor {mss_index}")

    def _on_save_clicked(self):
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

    # ------------------------------------------------------------------
    # Google Sheets handlers
    # ------------------------------------------------------------------

    async def _on_sheets_sign_in(self):
        """Trigger OAuth flow — opens browser."""
        if not os.path.exists("credentials.json"):
            show_error(
                self,
                "Setup Required",
                "credentials.json not found.\n\n"
                "To use Google Sheets sync, you need to:\n"
                "1. Create a Google Cloud project\n"
                "2. Enable Sheets & Drive APIs\n"
                "3. Create an OAuth Client ID (Desktop)\n"
                "4. Download credentials.json to the project folder",
            )
            return

        self.sheets_panel.set_auth_loading(True)
        self.signals.status_message.emit(
            "Opening browser for Google sign-in..."
        )

        success = await self.sheets_auth.authenticate_interactive()

        self.sheets_panel.set_auth_loading(False)

        if success:
            try:
                email = await self.sheets_service.fetch_user_email()
                self.signals.status_message.emit(f"Signed in as {email}")
            except Exception:
                self.signals.status_message.emit("Signed in to Google")
            # Auto-browse sheets after sign-in
            self.sheets_panel.update_state()
            await self._on_sheets_browse("")
        else:
            self.sheets_panel.show_auth_error(
                "Sign-in was cancelled or failed. Please try again."
            )
            self.signals.status_message.emit("Google sign-in failed")

    def _on_sheets_sign_out(self):
        """Sign out of Google after confirmation."""
        if not confirm_sign_out(self):
            return
        self.sheets_auth.sign_out()
        self.sheets_service.reset()
        self.sheets_panel.update_state()
        self.signals.status_message.emit("Signed out of Google")

    async def _on_sheets_browse(self, query: str):
        """Search/browse the user's Google Sheets."""
        try:
            sheets = await self.sheets_service.browse_sheets(query)
            self.sheets_panel.populate_sheet_list(sheets)
        except Exception as e:
            show_error(self, "Browse Failed", f"Could not list sheets:\n{e}")

    def _on_sheets_use_selected(self):
        """Select the highlighted sheet for syncing."""
        sheet = self.sheets_panel.get_selected_sheet()
        if sheet:
            self.sheets_service.select_sheet(sheet)
            self.sheets_panel.update_state()
            self.signals.status_message.emit(
                f'Sheet selected: "{sheet.title}"'
            )

    async def _on_sheets_create(self):
        """Create a new Google Sheet after asking for a name."""
        name = ask_sheet_name(self)
        if not name:
            return
        if not confirm_create_sheet(self, name):
            return

        try:
            self.signals.status_message.emit("Creating sheet...")
            sheet = await self.sheets_service.create_sheet(name)
            self.sheets_panel.update_state()
            self.signals.status_message.emit(
                f'Created sheet: "{sheet.title}"'
            )
        except Exception as e:
            show_error(self, "Create Failed", f"Could not create sheet:\n{e}")

    def _on_sheets_change(self):
        """Go back to sheet selection (State 1)."""
        self.sheets_service.select_sheet(None)
        self.sheets_panel.update_state()
        asyncio.ensure_future(self._on_sheets_browse(""))

    async def _on_sync_clicked(self):
        """Full sync flow: read sheet -> dedup with Gemini -> confirm -> write."""
        if not self.store.current_session or not self.store.current_session.items:
            show_error(
                self, "Nothing to Sync",
                "No items in the current session.\n"
                "Save some products first, then sync."
            )
            return

        items = self.store.current_session.items
        sheet = self.sheets_service.current_sheet

        # Step 1: Read existing data
        self.sheets_panel.show_sync_progress("Reading existing sheet data...")
        try:
            existing = await self.sheets_service.read_existing_items()
        except Exception as e:
            self.sheets_panel.show_sync_complete("Sync failed")
            show_error(
                self, "Read Failed",
                f"Could not read the sheet:\n{e}"
            )
            return

        # Step 2: Deduplicate with Gemini
        self.sheets_panel.show_sync_progress(
            "Checking for duplicates with Gemini..."
        )
        try:
            new_ids = await self.sheets_service.deduplicate(items, existing)
        except Exception:
            self.sheets_panel.show_sync_complete("Dedup failed")
            if confirm_sync_all_no_dedup(self):
                new_ids = [item.id for item in items]
            else:
                return

        dup_count = len(items) - len(new_ids)

        # Step 3: Confirm with user
        if not new_ids:
            self.sheets_panel.show_sync_complete(
                "All items already exist in the sheet."
            )
            show_sync_result(self, 0, sheet.title)
            return

        if not confirm_sync(
            self, len(items), sheet.title, len(new_ids), dup_count
        ):
            self.sheets_panel.show_sync_complete("Sync cancelled")
            return

        # Step 4: Write to sheet
        self.sheets_panel.show_sync_progress("Syncing items to sheet...")
        try:
            rows = await self.sheets_service.sync_items(items, new_ids)
            self.sheets_panel.show_sync_complete(
                f"Synced {rows} item(s) successfully"
            )
            show_sync_result(self, rows, sheet.title)
        except Exception as e:
            self.sheets_panel.show_sync_complete("Sync failed")
            show_error(self, "Sync Failed", f"Could not write to sheet:\n{e}")

    def _on_sheets_sync_voice(self):
        """Handle voice command 'sync to sheet' — switch tab and start sync."""
        self.tab_widget.setCurrentIndex(1)  # Switch to Sheets tab

        if not self.sheets_auth.is_authenticated:
            self.signals.status_message.emit(
                "Please sign in to Google first (see Sheets tab)"
            )
            return

        if not self.sheets_service.current_sheet:
            self.signals.status_message.emit(
                "Please select a sheet first (see Sheets tab)"
            )
            return

        asyncio.ensure_future(self._on_sync_clicked())
