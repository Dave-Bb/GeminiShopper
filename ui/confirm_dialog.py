"""Dark-themed confirmation dialogs for Sheets integration."""

from PyQt6.QtWidgets import QMessageBox, QWidget, QInputDialog


DIALOG_STYLE = """
QMessageBox {
    background-color: #1e1e2e;
}
QMessageBox QLabel {
    color: #cdd6f4;
    font-size: 13px;
}
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
    min-width: 80px;
}
QPushButton:hover {
    background-color: #45475a;
}
"""

INPUT_DIALOG_STYLE = """
QInputDialog {
    background-color: #1e1e2e;
}
QLabel {
    color: #cdd6f4;
    font-size: 13px;
}
QLineEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 12px;
    min-width: 80px;
}
QPushButton:hover {
    background-color: #45475a;
}
"""


def confirm_sync(
    parent: QWidget,
    item_count: int,
    sheet_name: str,
    new_count: int,
    dup_count: int,
) -> bool:
    """Ask the user to confirm syncing items to a sheet."""
    msg = QMessageBox(parent)
    msg.setWindowTitle("Confirm Sync")
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Question)

    text = f'Sync to "{sheet_name}"?\n\n'
    text += f"Items in current session: {item_count}\n"
    text += f"New items to add: {new_count}\n"
    if dup_count > 0:
        text += f"Duplicates skipped: {dup_count}\n"
    text += "\nProceed?"

    msg.setText(text)
    msg.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes


def confirm_create_sheet(parent: QWidget, title: str) -> bool:
    """Confirm creating a new Google Sheet."""
    msg = QMessageBox(parent)
    msg.setWindowTitle("Create New Sheet")
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setText(f'Create a new Google Sheet named "{title}"?')
    msg.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    msg.setDefaultButton(QMessageBox.StandardButton.Yes)
    return msg.exec() == QMessageBox.StandardButton.Yes


def confirm_sign_out(parent: QWidget) -> bool:
    """Confirm signing out of Google."""
    msg = QMessageBox(parent)
    msg.setWindowTitle("Sign Out")
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setText(
        "Sign out of Google?\n\n"
        "You'll need to re-authenticate to sync again."
    )
    msg.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes


def confirm_sync_all_no_dedup(parent: QWidget) -> bool:
    """Offer to sync all items when deduplication fails."""
    msg = QMessageBox(parent)
    msg.setWindowTitle("Deduplication Unavailable")
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setText(
        "Could not check for duplicates.\n\n"
        "Sync all items without checking for duplicates?"
    )
    msg.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    )
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes


def show_sync_result(parent: QWidget, rows_written: int, sheet_name: str):
    """Show a success message after sync."""
    msg = QMessageBox(parent)
    msg.setWindowTitle("Sync Complete")
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Information)
    if rows_written == 0:
        msg.setText(
            "All items already exist in the sheet.\nNothing new to sync."
        )
    else:
        msg.setText(
            f'Successfully synced {rows_written} item(s) to "{sheet_name}".'
        )
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()


def show_error(parent: QWidget, title: str, message: str):
    """Show an error dialog."""
    msg = QMessageBox(parent)
    msg.setWindowTitle(title)
    msg.setStyleSheet(DIALOG_STYLE)
    msg.setIcon(QMessageBox.Icon.Critical)
    msg.setText(message)
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()


def ask_sheet_name(parent: QWidget) -> str:
    """Ask the user for a name for the new Google Sheet.

    Returns the name string, or empty string if cancelled.
    """
    dlg = QInputDialog(parent)
    dlg.setWindowTitle("New Google Sheet")
    dlg.setLabelText("Sheet name:")
    dlg.setTextValue("GeminiShop Products")
    dlg.setStyleSheet(INPUT_DIALOG_STYLE)

    if dlg.exec():
        return dlg.textValue().strip()
    return ""
