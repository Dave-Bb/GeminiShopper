"""Screen overlays for visual feedback (monitor pulse, save confirmation, floating save button)."""

import math
from PyQt6.QtWidgets import QWidget, QPushButton, QApplication
from PyQt6.QtCore import Qt, QTimer, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QFont, QPen


def mss_index_to_qscreen(mss_index: int):
    """Match an mss monitor index to a QScreen by comparing geometry.

    mss and Qt may order monitors differently, so we match by
    the top-left (x, y) position which is consistent across both.
    """
    import mss as mss_lib
    with mss_lib.mss() as sct:
        if mss_index < 1 or mss_index >= len(sct.monitors):
            return QApplication.primaryScreen()
        mon = sct.monitors[mss_index]
        mss_x, mss_y = mon["left"], mon["top"]

    # Find the QScreen whose geometry origin is closest to the mss monitor
    best_screen = QApplication.primaryScreen()
    best_dist = float("inf")
    for screen in QApplication.screens():
        geo = screen.geometry()
        dist = abs(geo.x() - mss_x) + abs(geo.y() - mss_y)
        if dist < best_dist:
            best_dist = dist
            best_screen = screen
    return best_screen


class MonitorPulseOverlay(QWidget):
    """Full-screen border flash to confirm which monitor is being tracked."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._opacity = 1.0
        self._timer = QTimer()
        self._timer.timeout.connect(self._fade_step)
        self._step = 0

    def flash_on_monitor(self, screen):
        """Show a green border pulse on the given QScreen."""
        geo = screen.geometry()
        self.setGeometry(geo)
        self._opacity = 1.0
        self._step = 0
        self.show()
        self.raise_()
        self._timer.start(30)

    def _fade_step(self):
        self._step += 1
        self._opacity = max(0.0, 1.0 - self._step / 25)
        self.update()
        if self._step >= 25:
            self._timer.stop()
            self.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(166, 227, 161, int(180 * self._opacity))
        pen_width = 6
        painter.setPen(QPen(color, pen_width))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(
            pen_width // 2, pen_width // 2,
            self.width() - pen_width, self.height() - pen_width,
        )
        if self._opacity > 0.3:
            painter.setPen(Qt.PenStyle.NoPen)
            bg = QColor(30, 30, 46, int(200 * self._opacity))
            painter.setBrush(bg)
            label_w, label_h = 260, 36
            lx = (self.width() - label_w) // 2
            painter.drawRoundedRect(lx, 12, label_w, label_h, 8, 8)
            painter.setPen(QColor(166, 227, 161, int(255 * self._opacity)))
            painter.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
            painter.drawText(lx, 12, label_w, label_h, Qt.AlignmentFlag.AlignCenter,
                             "Tracking this monitor")
        painter.end()


class ProcessingOverlay(QWidget):
    """Spinning arc + 'Processing...' text shown while a save is in progress."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(160, 120)
        self._angle = 0
        self._timer = QTimer()
        self._timer.timeout.connect(self._spin_step)
        self._timeout = QTimer()
        self._timeout.setSingleShot(True)
        self._timeout.timeout.connect(self.dismiss)

    def show_on_screen(self, screen):
        """Show the spinner centered on the given screen. Auto-hides after 5s."""
        geo = screen.geometry()
        self.move(
            geo.x() + (geo.width() - self.width()) // 2,
            geo.y() + (geo.height() - self.height()) // 2,
        )
        self._angle = 0
        self.show()
        self.raise_()
        self._timer.start(30)
        self._timeout.start(5000)

    def dismiss(self):
        """Hide the spinner."""
        self._timer.stop()
        self._timeout.stop()
        self.hide()

    def _spin_step(self):
        self._angle = (self._angle + 12) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Background pill
        painter.setBrush(QColor(30, 30, 46, 230))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, w, h, 16, 16)

        # Border
        painter.setPen(QPen(QColor(137, 180, 250, 200), 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(2, 2, w - 4, h - 4, 14, 14)

        # Spinning arc
        cx, cy = w // 2, h // 2 - 10
        arc_rect = (cx - 22, cy - 22, 44, 44)
        painter.setPen(QPen(QColor(137, 180, 250, 255), 4,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(*arc_rect, self._angle * 16, 270 * 16)

        # "Processing..." text
        painter.setPen(QColor(205, 214, 244, 220))
        painter.setFont(QFont("Segoe UI", 10))
        painter.drawText(0, cy + 30, w, 20,
                         Qt.AlignmentFlag.AlignCenter, "Processing...")

        painter.end()


class SaveConfirmationOverlay(QWidget):
    """Green checkmark + product name that fades in/out on the tracked monitor."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._opacity = 0.0
        self._timer = QTimer()
        self._timer.timeout.connect(self._animate_step)
        self._step = 0
        self._product_name = ""

    def flash_on_screen(self, screen, product_name: str = ""):
        """Show a checkmark + product name in the center of the given screen."""
        self._product_name = product_name
        w = max(200, min(500, len(product_name) * 9 + 140)) if product_name else 120
        h = 130 if product_name else 120
        self.setFixedSize(w, h)

        geo = screen.geometry()
        self.move(
            geo.x() + (geo.width() - self.width()) // 2,
            geo.y() + (geo.height() - self.height()) // 2,
        )
        self._step = 0
        self._opacity = 0.0
        self.show()
        self.raise_()
        self._timer.start(25)

    def _animate_step(self):
        self._step += 1
        if self._step <= 8:
            self._opacity = self._step / 8
        elif self._step <= 25:
            self._opacity = 1.0
        elif self._step <= 40:
            self._opacity = max(0.0, 1.0 - (self._step - 25) / 15)
        else:
            self._timer.stop()
            self.hide()
            return
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        h = self.height()
        alpha = self._opacity

        bg = QColor(30, 30, 46, int(230 * alpha))
        painter.setBrush(bg)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, w, h, 16, 16)

        border = QColor(166, 227, 161, int(200 * alpha))
        painter.setPen(QPen(border, 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(2, 2, w - 4, h - 4, 14, 14)

        check_color = QColor(166, 227, 161, int(255 * alpha))
        if self._product_name:
            cx, cy = 55, h // 2 - 5
        else:
            cx, cy = w // 2, h // 2

        painter.setPen(QPen(check_color, 2))
        painter.setBrush(QColor(166, 227, 161, int(30 * alpha)))
        painter.drawEllipse(cx - 30, cy - 30, 60, 60)

        painter.setPen(QPen(check_color, 5, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawLine(QPoint(cx - 14, cy), QPoint(cx - 4, cy + 12))
        painter.drawLine(QPoint(cx - 4, cy + 12), QPoint(cx + 16, cy - 12))

        if self._product_name:
            painter.setPen(QColor(205, 214, 244, int(255 * alpha)))
            painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            text_x = cx + 40
            text_w = w - text_x - 12
            painter.drawText(text_x, cy - 22, text_w, 20,
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             "Saved!")
            painter.setPen(QColor(166, 227, 161, int(220 * alpha)))
            painter.setFont(QFont("Segoe UI", 9))
            display_name = self._product_name
            if len(display_name) > 45:
                display_name = display_name[:42] + "..."
            painter.drawText(text_x, cy + 2, text_w, 20,
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                             display_name)

        painter.end()


class FloatingSaveButton(QWidget):
    """Always-on-top floating Save button that lives on the tracked monitor."""

    save_clicked = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(140, 48)

        self._btn = QPushButton("Save Product", self)
        self._btn.setFixedSize(130, 40)
        self._btn.move(5, 4)
        self._btn.setStyleSheet("""
            QPushButton {
                background-color: #a6e3a1; color: #1e1e2e;
                border: none; border-radius: 10px;
                padding: 8px 16px; font-weight: bold; font-size: 13px;
            }
            QPushButton:hover { background-color: #c6f0c1; }
            QPushButton:pressed { background-color: #82d980; }
        """)
        self._btn.clicked.connect(self.save_clicked.emit)

        self._current_screen = None
        self._drag_offset = None

    def place_on_screen(self, screen):
        """Position the button at bottom-center of the given screen."""
        self._current_screen = screen
        geo = screen.geometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + geo.height() - self.height() - 60
        self.move(x, y)
        self.show()
        self.raise_()

    def mousePressEvent(self, event):
        """Allow dragging the button around."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self._drag_offset:
            self.move(self.pos() + event.position().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None

    def paintEvent(self, event):
        # Draw a subtle shadow/background behind the button
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(30, 30, 46, 160))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, self.width(), self.height(), 12, 12)
        painter.end()


class LiveCaptureBorder(QWidget):
    """Persistent thin blue border + red dot label while screen capture is active."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._dot_visible = True
        self._blink_timer = QTimer()
        self._blink_timer.timeout.connect(self._blink)

    def show_on_screen(self, screen):
        """Show the border overlay covering the entire screen."""
        geo = screen.geometry()
        self.setGeometry(geo)
        self._dot_visible = True
        self.show()
        self.raise_()
        self._blink_timer.start(800)

    def dismiss(self):
        self._blink_timer.stop()
        self.hide()

    def _blink(self):
        self._dot_visible = not self._dot_visible
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Thin blue border around the entire screen
        border_color = QColor(137, 180, 250, 120)
        painter.setPen(QPen(border_color, 3))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(1, 1, w - 2, h - 2)

        # Bottom-right label background
        label_w, label_h = 260, 28
        lx = w - label_w - 12
        ly = h - label_h - 10
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(20, 20, 30, 160))
        painter.drawRoundedRect(lx, ly, label_w, label_h, 6, 6)

        # Red recording dot (blinking)
        if self._dot_visible:
            painter.setBrush(QColor(243, 80, 80, 220))
        else:
            painter.setBrush(QColor(243, 80, 80, 80))
        painter.setPen(Qt.PenStyle.NoPen)
        dot_x = lx + 12
        dot_y = ly + label_h // 2
        painter.drawEllipse(QPoint(dot_x, dot_y), 5, 5)

        # Label text
        painter.setPen(QColor(205, 214, 244, 180))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(
            dot_x + 12, ly, label_w - 24, label_h,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            "Gemini Live Screen Capture",
        )

        painter.end()
