"""Connection and status indicators."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, pyqtSignal


class StatusPanel(QWidget):
    """Bottom section of the left panel — connection/mic/screen status."""

    save_clicked = pyqtSignal()  # emitted when user clicks Save Product

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        # Divider
        divider = QLabel("Status")
        divider.setStyleSheet("color: #cdd6f4; font-size: 14px; font-weight: bold;")
        layout.addWidget(divider)

        # Connection status
        self._conn_dot = QLabel("●")
        self._conn_label = QLabel("Disconnected")
        conn_row = QHBoxLayout()
        self._conn_dot.setStyleSheet("color: #f38ba8; font-size: 14px;")
        self._conn_label.setStyleSheet("color: #f38ba8; font-size: 12px;")
        conn_row.addWidget(self._conn_dot)
        conn_row.addWidget(self._conn_label)
        conn_row.addStretch()
        layout.addLayout(conn_row)

        # Mic status
        self._mic_dot = QLabel("●")
        self._mic_label = QLabel("Mic: Active")
        mic_row = QHBoxLayout()
        self._mic_dot.setStyleSheet("color: #a6e3a1; font-size: 14px;")
        self._mic_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
        mic_row.addWidget(self._mic_dot)
        mic_row.addWidget(self._mic_label)
        mic_row.addStretch()
        layout.addLayout(mic_row)

        # Screen status
        self._screen_dot = QLabel("●")
        self._screen_label = QLabel("Screen: Sharing")
        screen_row = QHBoxLayout()
        self._screen_dot.setStyleSheet("color: #a6e3a1; font-size: 14px;")
        self._screen_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
        screen_row.addWidget(self._screen_dot)
        screen_row.addWidget(self._screen_label)
        screen_row.addStretch()
        layout.addLayout(screen_row)

        # Save Product button
        self.save_btn = QPushButton("Save Product")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #a6e3a1; color: #1e1e2e;
                border: none; border-radius: 6px;
                padding: 8px; font-weight: bold; font-size: 13px;
            }
            QPushButton:hover { background-color: #c6f0c1; }
        """)
        self.save_btn.clicked.connect(self.save_clicked.emit)
        layout.addWidget(self.save_btn)

        # Mute mic button
        self.mute_btn = QPushButton("Mute Mic")
        self.mute_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #cdd6f4;
                border: 1px solid #45475a; border-radius: 6px;
                padding: 6px; font-size: 12px;
            }
            QPushButton:hover { background-color: #45475a; }
        """)
        layout.addWidget(self.mute_btn)

        # Pause screen button
        self.pause_btn = QPushButton("Pause Screen")
        self.pause_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244; color: #cdd6f4;
                border: 1px solid #45475a; border-radius: 6px;
                padding: 6px; font-size: 12px;
            }
            QPushButton:hover { background-color: #45475a; }
        """)
        layout.addWidget(self.pause_btn)

        # Status message
        self._status_msg = QLabel("")
        self._status_msg.setStyleSheet("color: #6c7086; font-size: 10px;")
        self._status_msg.setWordWrap(True)
        layout.addWidget(self._status_msg)

    def set_connected(self, connected: bool):
        if connected:
            self._conn_dot.setStyleSheet("color: #a6e3a1; font-size: 14px;")
            self._conn_label.setText("Connected")
            self._conn_label.setStyleSheet("color: #a6e3a1; font-size: 12px;")
        else:
            self._conn_dot.setStyleSheet("color: #f38ba8; font-size: 14px;")
            self._conn_label.setText("Disconnected")
            self._conn_label.setStyleSheet("color: #f38ba8; font-size: 12px;")

    def set_mic_muted(self, muted: bool):
        if muted:
            self._mic_dot.setStyleSheet("color: #f38ba8; font-size: 14px;")
            self._mic_label.setText("Mic: Muted")
            self.mute_btn.setText("Unmute Mic")
        else:
            self._mic_dot.setStyleSheet("color: #a6e3a1; font-size: 14px;")
            self._mic_label.setText("Mic: Active")
            self.mute_btn.setText("Mute Mic")

    def set_screen_paused(self, paused: bool):
        if paused:
            self._screen_dot.setStyleSheet("color: #fab387; font-size: 14px;")
            self._screen_label.setText("Screen: Paused")
            self.pause_btn.setText("Resume Screen")
        else:
            self._screen_dot.setStyleSheet("color: #a6e3a1; font-size: 14px;")
            self._screen_label.setText("Screen: Sharing")
            self.pause_btn.setText("Pause Screen")

    def set_status_message(self, msg: str):
        self._status_msg.setText(msg)
