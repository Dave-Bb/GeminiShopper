"""Google Sheets integration panel — 3-state UI with auth, browse, sync."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QStackedWidget,
    QProgressBar, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal

from sheets_auth import SheetsAuth
from sheets_service import SheetsService, SheetInfo


class SheetsPanel(QWidget):
    """Multi-state panel for Google Sheets integration.

    States (via QStackedWidget):
        0 — Not authenticated: sign-in prompt
        1 — Authenticated, no sheet selected: browse/create
        2 — Sheet selected, ready to sync
    """

    # Signals for MainWindow to connect
    sign_in_clicked = pyqtSignal()
    sign_out_clicked = pyqtSignal()
    browse_clicked = pyqtSignal(str)       # search query
    use_selected_clicked = pyqtSignal()
    create_sheet_clicked = pyqtSignal()
    sync_clicked = pyqtSignal()
    change_sheet_clicked = pyqtSignal()

    def __init__(self, auth: SheetsAuth, service: SheetsService, parent=None):
        super().__init__(parent)
        self.auth = auth
        self.service = service
        self._sheet_data: list[SheetInfo] = []
        self._build_ui()
        self.update_state()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Header row
        header_row = QHBoxLayout()
        title = QLabel("Google Sheets")
        title.setStyleSheet(
            "color: #cdd6f4; font-size: 16px; font-weight: bold;"
        )
        header_row.addWidget(title)
        header_row.addStretch()

        self._account_label = QLabel("")
        self._account_label.setStyleSheet(
            "color: #6c7086; font-size: 11px;"
        )
        header_row.addWidget(self._account_label)
        layout.addLayout(header_row)

        # Stacked widget for the 3 states
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_auth_page())     # 0
        self._stack.addWidget(self._build_select_page())   # 1
        self._stack.addWidget(self._build_sync_page())     # 2
        layout.addWidget(self._stack, 1)

    # -- State 0: Auth page -----------------------------------------------

    def _build_auth_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(14)

        icon = QLabel("Sheets")
        icon.setStyleSheet(
            "color: #89b4fa; font-size: 28px; font-weight: bold;"
        )
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon)

        desc = QLabel(
            "Connect your Google account to sync\n"
            "tracked items to Google Sheets."
        )
        desc.setStyleSheet("color: #a6adc8; font-size: 12px;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        lay.addWidget(desc)

        self._auth_btn = QPushButton("Sign in with Google")
        self._auth_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._auth_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa; color: #1e1e2e;
                border: none; border-radius: 6px;
                padding: 10px 24px; font-weight: bold; font-size: 13px;
            }
            QPushButton:hover { background-color: #b4d0fb; }
            QPushButton:disabled { background-color: #45475a; color: #585b70; }
        """)
        self._auth_btn.setFixedWidth(200)
        self._auth_btn.clicked.connect(self.sign_in_clicked.emit)
        lay.addWidget(self._auth_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        note = QLabel(
            "Opens your browser for Google sign-in.\n"
            "Credentials are stored securely in your\n"
            "OS credential manager — never as files."
        )
        note.setStyleSheet("color: #585b70; font-size: 10px;")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(note)

        self._auth_error_label = QLabel("")
        self._auth_error_label.setStyleSheet(
            "color: #f38ba8; font-size: 11px;"
        )
        self._auth_error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._auth_error_label.setWordWrap(True)
        self._auth_error_label.hide()
        lay.addWidget(self._auth_error_label)

        return page

    # -- State 1: Sheet selection page ------------------------------------

    def _build_select_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setSpacing(8)

        # Search bar
        search_row = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search your Google Sheets...")
        self._search_input.setStyleSheet("""
            QLineEdit {
                background-color: #313244; color: #cdd6f4;
                border: 1px solid #45475a; border-radius: 6px;
                padding: 6px 10px; font-size: 12px;
            }
        """)
        self._search_input.returnPressed.connect(
            lambda: self.browse_clicked.emit(self._search_input.text())
        )
        search_row.addWidget(self._search_input, 1)

        self._search_btn = QPushButton("Search")
        self._search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._search_btn.setStyleSheet("""
            QPushButton {
                background-color: #45475a; color: #cdd6f4;
                border: none; border-radius: 6px;
                padding: 6px 12px; font-size: 12px;
            }
            QPushButton:hover { background-color: #585b70; }
        """)
        self._search_btn.clicked.connect(
            lambda: self.browse_clicked.emit(self._search_input.text())
        )
        search_row.addWidget(self._search_btn)
        lay.addLayout(search_row)

        # Sheet list
        self._sheet_list = QListWidget()
        self._sheet_list.setStyleSheet("""
            QListWidget {
                background-color: #1e1e2e; color: #cdd6f4;
                border: 1px solid #313244; border-radius: 6px;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #313244;
            }
            QListWidget::item:selected {
                background-color: #313244;
            }
            QListWidget::item:hover {
                background-color: #262637;
            }
        """)
        self._sheet_list.itemSelectionChanged.connect(self._on_selection_changed)
        lay.addWidget(self._sheet_list, 1)

        self._list_hint = QLabel("Sign in to see your sheets, or create a new one.")
        self._list_hint.setStyleSheet("color: #6c7086; font-size: 11px;")
        self._list_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._list_hint)

        # Action buttons
        btn_row = QHBoxLayout()

        self._use_btn = QPushButton("Use Selected")
        self._use_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._use_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa; color: #1e1e2e;
                border: none; border-radius: 6px;
                padding: 8px 16px; font-weight: bold; font-size: 12px;
            }
            QPushButton:hover { background-color: #b4d0fb; }
            QPushButton:disabled { background-color: #45475a; color: #585b70; }
        """)
        self._use_btn.setEnabled(False)
        self._use_btn.clicked.connect(self.use_selected_clicked.emit)
        btn_row.addWidget(self._use_btn)

        self._create_btn = QPushButton("Create New Sheet")
        self._create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._create_btn.setStyleSheet("""
            QPushButton {
                background-color: #a6e3a1; color: #1e1e2e;
                border: none; border-radius: 6px;
                padding: 8px 16px; font-weight: bold; font-size: 12px;
            }
            QPushButton:hover { background-color: #c6f0c1; }
        """)
        self._create_btn.clicked.connect(self.create_sheet_clicked.emit)
        btn_row.addWidget(self._create_btn)

        lay.addLayout(btn_row)

        # Sign out
        self._signout_btn_select = QPushButton("Sign Out")
        self._signout_btn_select.setFlat(True)
        self._signout_btn_select.setCursor(Qt.CursorShape.PointingHandCursor)
        self._signout_btn_select.setStyleSheet(
            "color: #f38ba8; font-size: 11px; text-decoration: underline;"
        )
        self._signout_btn_select.clicked.connect(self.sign_out_clicked.emit)
        lay.addWidget(
            self._signout_btn_select,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

        return page

    # -- State 2: Sync page -----------------------------------------------

    def _build_sync_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setSpacing(10)

        # Current sheet info
        self._sheet_name_label = QLabel("No sheet selected")
        self._sheet_name_label.setStyleSheet(
            "color: #a6e3a1; font-size: 14px; font-weight: bold;"
        )
        lay.addWidget(self._sheet_name_label)

        self._sheet_url_label = QLabel("")
        self._sheet_url_label.setStyleSheet("color: #89b4fa; font-size: 11px;")
        self._sheet_url_label.setOpenExternalLinks(True)
        lay.addWidget(self._sheet_url_label)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #313244;")
        lay.addWidget(divider)

        # Sync status
        self._sync_status = QLabel("Ready to sync")
        self._sync_status.setStyleSheet("color: #a6adc8; font-size: 12px;")
        self._sync_status.setWordWrap(True)
        lay.addWidget(self._sync_status)

        # Progress bar (hidden by default)
        self._progress = QProgressBar()
        self._progress.setStyleSheet("""
            QProgressBar {
                background-color: #313244; border: none; border-radius: 4px;
                height: 8px; text-align: center;
            }
            QProgressBar::chunk {
                background-color: #89b4fa; border-radius: 4px;
            }
        """)
        self._progress.setTextVisible(False)
        self._progress.hide()
        lay.addWidget(self._progress)

        # Sync button
        self._sync_btn = QPushButton("Sync Items to Sheet")
        self._sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sync_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa; color: #1e1e2e;
                border: none; border-radius: 6px;
                padding: 10px 24px; font-weight: bold; font-size: 14px;
            }
            QPushButton:hover { background-color: #b4d0fb; }
            QPushButton:disabled { background-color: #45475a; color: #585b70; }
        """)
        self._sync_btn.clicked.connect(self.sync_clicked.emit)
        lay.addWidget(self._sync_btn)

        # Change sheet
        self._change_btn = QPushButton("Change Sheet")
        self._change_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._change_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #cdd6f4;
                border: 1px solid #45475a; border-radius: 6px;
                padding: 6px 12px; font-size: 12px;
            }
            QPushButton:hover { background-color: #45475a; }
        """)
        self._change_btn.clicked.connect(self.change_sheet_clicked.emit)
        lay.addWidget(self._change_btn)

        lay.addStretch()

        # Sign out
        self._signout_btn_sync = QPushButton("Sign Out")
        self._signout_btn_sync.setFlat(True)
        self._signout_btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self._signout_btn_sync.setStyleSheet(
            "color: #f38ba8; font-size: 11px; text-decoration: underline;"
        )
        self._signout_btn_sync.clicked.connect(self.sign_out_clicked.emit)
        lay.addWidget(
            self._signout_btn_sync,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

        return page

    # ------------------------------------------------------------------
    # State management
    # ------------------------------------------------------------------

    def update_state(self):
        """Show the correct page based on auth/sheet state."""
        if not self.auth.is_authenticated:
            self._stack.setCurrentIndex(0)
            self._account_label.setText("")
        elif not self.service.current_sheet:
            self._stack.setCurrentIndex(1)
            self._account_label.setText(
                self.service.user_email or "Connected"
            )
        else:
            self._stack.setCurrentIndex(2)
            sheet = self.service.current_sheet
            self._sheet_name_label.setText(sheet.title)
            self._sheet_url_label.setText(
                f'<a href="{sheet.url}" '
                f'style="color: #89b4fa;">Open in Google Sheets</a>'
            )
            self._account_label.setText(
                self.service.user_email or "Connected"
            )

    def populate_sheet_list(self, sheets: list[SheetInfo]):
        """Fill the sheet browser list."""
        self._sheet_data = sheets
        self._sheet_list.clear()
        for sheet in sheets:
            item = QListWidgetItem(sheet.title)
            item.setData(Qt.ItemDataRole.UserRole, sheet)
            self._sheet_list.addItem(item)

        if not sheets:
            self._list_hint.setText("No sheets found. Try a different search or create a new one.")
            self._list_hint.show()
        else:
            self._list_hint.setText(f"{len(sheets)} sheet(s) found")
            self._list_hint.show()

        self._use_btn.setEnabled(False)

    def get_selected_sheet(self) -> SheetInfo | None:
        """Return the SheetInfo selected in the list, or None."""
        items = self._sheet_list.selectedItems()
        if items:
            return items[0].data(Qt.ItemDataRole.UserRole)
        return None

    # -- Sync progress helpers --------------------------------------------

    def show_sync_progress(self, message: str):
        self._sync_status.setText(message)
        self._progress.setRange(0, 0)  # indeterminate
        self._progress.show()
        self._sync_btn.setEnabled(False)
        self._change_btn.setEnabled(False)

    def show_sync_complete(self, message: str):
        self._sync_status.setText(message)
        self._progress.hide()
        self._sync_btn.setEnabled(True)
        self._change_btn.setEnabled(True)

    def show_auth_error(self, message: str):
        self._auth_error_label.setText(message)
        self._auth_error_label.show()
        self._auth_btn.setEnabled(True)

    def set_auth_loading(self, loading: bool):
        self._auth_btn.setEnabled(not loading)
        if loading:
            self._auth_btn.setText("Waiting for browser...")
            self._auth_error_label.hide()
        else:
            self._auth_btn.setText("Sign in with Google")

    # -- Internal ---------------------------------------------------------

    def _on_selection_changed(self):
        self._use_btn.setEnabled(
            len(self._sheet_list.selectedItems()) > 0
        )
