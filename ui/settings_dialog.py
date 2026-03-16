"""Settings dialog for API key and app configuration."""

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QGroupBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
import keyring


class SettingsDialog(QDialog):
    """Dialog for managing API key and other settings."""

    api_key_changed = pyqtSignal(str)  # Emitted when API key is saved

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("GeminiShop Settings")
        self.setMinimumWidth(500)
        self.setup_ui()
        self.load_api_key()

    def setup_ui(self):
        """Create the settings UI."""
        layout = QVBoxLayout(self)

        # API Key Section
        api_group = QGroupBox("Gemini API Key")
        api_layout = QVBoxLayout(api_group)

        # Info label
        info_label = QLabel(
            "Enter your Google AI Studio API key.\n"
            "Get one at: https://aistudio.google.com/app/apikey"
        )
        info_label.setWordWrap(True)
        api_layout.addWidget(info_label)

        # API key input
        key_layout = QHBoxLayout()
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setPlaceholderText("AIza...")
        key_layout.addWidget(QLabel("API Key:"))
        key_layout.addWidget(self.api_key_input)

        # Show/Hide button
        self.show_hide_btn = QPushButton("Show")
        self.show_hide_btn.setFixedWidth(60)
        self.show_hide_btn.clicked.connect(self.toggle_api_key_visibility)
        key_layout.addWidget(self.show_hide_btn)

        api_layout.addLayout(key_layout)

        # Buttons
        button_layout = QHBoxLayout()

        self.test_btn = QPushButton("Test Key")
        self.test_btn.clicked.connect(self.test_api_key)
        button_layout.addWidget(self.test_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save_api_key)
        button_layout.addWidget(self.save_btn)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_api_key)
        button_layout.addWidget(self.clear_btn)

        api_layout.addLayout(button_layout)
        layout.addWidget(api_group)

        # Status label
        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Close button
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        close_layout.addWidget(close_btn)
        layout.addLayout(close_layout)

    def toggle_api_key_visibility(self):
        """Toggle between showing and hiding the API key."""
        if self.api_key_input.echoMode() == QLineEdit.EchoMode.Password:
            self.api_key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.show_hide_btn.setText("Hide")
        else:
            self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.show_hide_btn.setText("Show")

    def load_api_key(self):
        """Load API key from keyring."""
        try:
            api_key = keyring.get_password("GeminiShop", "google_api_key")
            if api_key:
                self.api_key_input.setText(api_key)
                self.status_label.setText("✓ API key loaded from secure storage")
                self.status_label.setStyleSheet("color: green;")
        except Exception as e:
            print(f"[SETTINGS] Failed to load API key: {e}")

    def save_api_key(self):
        """Save API key to keyring."""
        api_key = self.api_key_input.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Empty Key", "Please enter an API key.")
            return

        try:
            keyring.set_password("GeminiShop", "google_api_key", api_key)
            self.status_label.setText("✓ API key saved securely!")
            self.status_label.setStyleSheet("color: green;")
            self.api_key_changed.emit(api_key)

            QMessageBox.information(
                self,
                "Success",
                "API key saved! The application will reconnect with the new key."
            )
        except Exception as e:
            QMessageBox.critical(
                self, "Error", f"Failed to save API key: {e}"
            )

    def clear_api_key(self):
        """Clear API key from keyring."""
        reply = QMessageBox.question(
            self,
            "Confirm Clear",
            "Are you sure you want to clear the API key?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                keyring.delete_password("GeminiShop", "google_api_key")
                self.api_key_input.clear()
                self.status_label.setText("API key cleared")
                self.status_label.setStyleSheet("color: gray;")
            except Exception as e:
                print(f"[SETTINGS] Failed to clear API key: {e}")

    def test_api_key(self):
        """Test if the API key works."""
        api_key = self.api_key_input.text().strip()
        if not api_key:
            QMessageBox.warning(self, "Empty Key", "Please enter an API key first.")
            return

        self.status_label.setText("Testing API key...")
        self.status_label.setStyleSheet("color: blue;")
        self.test_btn.setEnabled(False)

        # Test the API key
        try:
            from google import genai

            client = genai.Client(api_key=api_key)

            # Simple test: list models
            models = list(client.models.list())

            if models:
                self.status_label.setText(
                    f"✓ API key is valid! Found {len(models)} available models."
                )
                self.status_label.setStyleSheet("color: green;")
                QMessageBox.information(
                    self, "Success", "API key is valid and working!"
                )
            else:
                self.status_label.setText("⚠ API key accepted but no models found")
                self.status_label.setStyleSheet("color: orange;")

        except Exception as e:
            self.status_label.setText(f"✗ API key test failed: {str(e)}")
            self.status_label.setStyleSheet("color: red;")
            QMessageBox.critical(
                self,
                "API Key Test Failed",
                f"The API key appears to be invalid:\n\n{str(e)}"
            )
        finally:
            self.test_btn.setEnabled(True)

    @staticmethod
    def get_api_key():
        """Static method to retrieve API key from keyring."""
        try:
            return keyring.get_password("GeminiShop", "google_api_key")
        except Exception as e:
            print(f"[SETTINGS] Failed to retrieve API key: {e}")
            return None
