"""Session controls panel."""

import mss
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox, QPushButton, QLineEdit,
)
from PyQt6.QtCore import Qt, pyqtSignal

from config import CATEGORIES
from ui.styles import COLORS


class SessionPanel(QWidget):
    """Left-panel session controls."""

    new_session_requested = pyqtSignal(str, str)  # category, name
    end_session_requested = pyqtSignal()
    monitor_changed = pyqtSignal(int)  # mss monitor index (1-based)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(220)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Title
        title = QLabel("Session")
        title.setStyleSheet(f"color: {COLORS['text']}; font-size: 16px; font-weight: 600;")
        layout.addWidget(title)

        # Monitor selector
        mon_label = QLabel("Monitor")
        mon_label.setStyleSheet(f"color: {COLORS['subtext0']}; font-size: 11px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;")
        layout.addWidget(mon_label)

        self.monitor_combo = QComboBox()
        self._populate_monitors()
        self.monitor_combo.currentIndexChanged.connect(self._on_monitor_changed)
        layout.addWidget(self.monitor_combo)

        # Category dropdown
        cat_label = QLabel("Category")
        cat_label.setStyleSheet(f"color: {COLORS['subtext0']}; font-size: 11px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;")
        layout.addWidget(cat_label)

        self.category_combo = QComboBox()
        for cat in CATEGORIES:
            self.category_combo.addItem(cat.capitalize(), cat)
        layout.addWidget(self.category_combo)

        # Session name input
        name_label = QLabel("Session Name (optional)")
        name_label.setStyleSheet(f"color: {COLORS['subtext0']}; font-size: 11px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;")
        layout.addWidget(name_label)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g. Birthday telescope hunt")
        layout.addWidget(self.name_input)

        # New Session button
        self.new_btn = QPushButton("New Session")
        self.new_btn.setObjectName("primaryButton")
        self.new_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['blue']};
                color: #000000;
                border: none;
                border-radius: 6px;
                padding: 10px 12px;
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['lavender']};
            }}
        """)
        self.new_btn.clicked.connect(self._on_new_session)
        layout.addWidget(self.new_btn)

        # End Session button
        self.end_btn = QPushButton("End Session")
        self.end_btn.setEnabled(False)
        self.end_btn.clicked.connect(self._on_end_session)
        layout.addWidget(self.end_btn)

        # Session info
        self._session_info = QLabel("No active session")
        self._session_info.setStyleSheet(f"color: {COLORS['overlay0']}; font-size: 11px;")
        self._session_info.setWordWrap(True)
        layout.addWidget(self._session_info)

        # Item count
        self._item_count = QLabel("")
        self._item_count.setStyleSheet(f"color: {COLORS['green']}; font-size: 14px; font-weight: 600;")
        layout.addWidget(self._item_count)

        layout.addStretch()

    def _populate_monitors(self):
        with mss.mss() as sct:
            for i, m in enumerate(sct.monitors):
                if i == 0:
                    continue
                self.monitor_combo.addItem(
                    f"Monitor {i} ({m['width']}x{m['height']})", i
                )

    def _on_monitor_changed(self, combo_index):
        if combo_index >= 0:
            mss_index = self.monitor_combo.currentData()
            self.monitor_changed.emit(mss_index)

    def _on_new_session(self):
        category = self.category_combo.currentData()
        name = self.name_input.text().strip()
        self.new_session_requested.emit(category, name)

    def _on_end_session(self):
        self.end_session_requested.emit()

    def update_session(self, category: str, name: str):
        self._session_info.setText(f"Active: {name}\nCategory: {category}")
        self._session_info.setStyleSheet(f"color: {COLORS['green']}; font-size: 11px;")
        self.end_btn.setEnabled(True)
        self._item_count.setText("0 items")

    def update_item_count(self, count: int):
        self._item_count.setText(f"{count} item{'s' if count != 1 else ''}")

    def clear_session(self):
        self._session_info.setText("No active session")
        self._session_info.setStyleSheet(f"color: {COLORS['overlay0']}; font-size: 11px;")
        self.end_btn.setEnabled(False)
        self._item_count.setText("")
