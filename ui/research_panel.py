"""Research results panel — displays ADK agent findings with clickable links."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QPushButton,
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from ui.styles import COLORS


class ResearchResultCard(QFrame):
    """Single product result card with price, retailer, and clickable link."""

    def __init__(self, result, is_best_price=False, parent=None):
        super().__init__(parent)
        self.result = result
        self.setObjectName("researchCard")
        border_color = COLORS['green'] if is_best_price else COLORS['surface1']
        hover_border = COLORS['green'] if is_best_price else COLORS['surface2']
        self.setStyleSheet(f"""
            QFrame#researchCard {{
                background-color: {COLORS['surface0']};
                border: 2px solid {border_color};
                border-radius: 8px;
                padding: 14px;
                margin: 4px;
            }}
            QFrame#researchCard:hover {{
                background-color: {COLORS['surface1']};
                border-color: {hover_border};
            }}
        """)
        self._build_ui(is_best_price)

    def _build_ui(self, is_best_price):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        # Best price badge
        if is_best_price:
            badge = QLabel("BEST PRICE")
            badge.setStyleSheet(
                f"background: {COLORS['green']}; color: {COLORS['crust']}; padding: 3px 10px; "
                "border-radius: 4px; font-size: 10px; font-weight: 600; letter-spacing: 0.5px;"
            )
            badge.setFixedWidth(90)
            layout.addWidget(badge)

        # Product title
        name_label = QLabel(self.result.title)
        name_label.setStyleSheet(
            f"color: {COLORS['text']}; font-weight: 600; font-size: 13px;"
        )
        name_label.setWordWrap(True)
        layout.addWidget(name_label)

        # Price + retailer row
        price_row = QHBoxLayout()
        if self.result.price:
            price_label = QLabel(self.result.price)
            price_label.setStyleSheet(
                f"font-size: 17px; font-weight: 600; color: {COLORS['green']};"
            )
            price_row.addWidget(price_label)

        if self.result.retailer:
            retailer_label = QLabel(self.result.retailer)
            retailer_label.setStyleSheet(f"color: {COLORS['overlay2']}; font-size: 12px;")
            price_row.addWidget(retailer_label)

        price_row.addStretch()

        if self.result.rating:
            rating_label = QLabel(self.result.rating)
            rating_label.setStyleSheet(f"color: {COLORS['yellow']}; font-size: 11px;")
            price_row.addWidget(rating_label)

        layout.addLayout(price_row)

        # Deal badge
        if self.result.deal:
            deal_label = QLabel(f"DEAL: {self.result.deal}")
            deal_label.setStyleSheet(
                f"background: {COLORS['red']}; color: {COLORS['crust']}; padding: 3px 10px; "
                "border-radius: 4px; font-size: 11px; font-weight: 600;"
            )
            deal_label.setWordWrap(True)
            layout.addWidget(deal_label)

        # Snippet
        if self.result.snippet:
            snippet_label = QLabel(self.result.snippet)
            snippet_label.setStyleSheet(f"color: {COLORS['overlay2']}; font-size: 11px;")
            snippet_label.setWordWrap(True)
            layout.addWidget(snippet_label)

        # Open link button
        if self.result.url:
            retailer_name = self.result.retailer or "website"
            open_btn = QPushButton(f"Open on {retailer_name} →")
            open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {COLORS['blue']}; border: none;
                    text-align: left; padding: 4px 0; font-size: 12px; font-weight: 500;
                }}
                QPushButton:hover {{ color: {COLORS['lavender']}; }}
            """)
            url = self.result.url
            open_btn.clicked.connect(
                lambda checked, u=url: QDesktopServices.openUrl(QUrl(u))
            )
            layout.addWidget(open_btn)


class ResearchPanel(QWidget):
    """Panel showing research results with product cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # Header
        header = QLabel("Research Results")
        header.setStyleSheet(
            f"font-size: 16px; font-weight: 600; color: {COLORS['text']};"
        )
        layout.addWidget(header)

        # Status label
        self.status_label = QLabel(
            'Say "research this" or "find this cheaper" to start.'
        )
        self.status_label.setStyleSheet(
            f"color: {COLORS['overlay0']}; font-size: 12px; font-style: italic;"
        )
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        # Scroll area for result cards (uses global stylesheet)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(6)
        self.results_layout.addStretch()
        self.scroll.setWidget(self.results_container)
        layout.addWidget(self.scroll, 1)

        # Recommendation summary box (hidden by default)
        self.recommendation_box = QLabel("")
        self.recommendation_box.setWordWrap(True)
        self.recommendation_box.setStyleSheet(
            f"background: {COLORS['surface0']}; padding: 12px; border-radius: 8px; "
            f"color: {COLORS['text']}; font-size: 13px; border: 1px solid {COLORS['surface1']};"
        )
        self.recommendation_box.setVisible(False)
        layout.addWidget(self.recommendation_box)

    def show_loading(self, query):
        """Show loading state when research starts."""
        self.status_label.setText(f"Researching: {query}...")
        self.status_label.setStyleSheet(
            f"color: {COLORS['blue']}; font-size: 12px; font-style: italic;"
        )
        self.status_label.setVisible(True)
        self.recommendation_box.setVisible(False)
        self._clear_results()

    def show_results(self, data):
        """Display research results from ADK agents."""
        self._clear_results()

        if data.error:
            self.status_label.setText(f"Research failed: {data.error}")
            self.status_label.setStyleSheet(
                f"color: {COLORS['red']}; font-size: 12px; font-style: italic;"
            )
            self.status_label.setVisible(True)
            return

        if not data.results and not data.summary:
            self.status_label.setText("No results found. Try a different search.")
            self.status_label.setStyleSheet(
                f"color: {COLORS['overlay0']}; font-size: 12px; font-style: italic;"
            )
            self.status_label.setVisible(True)
            return

        # Show summary
        if data.summary:
            self.status_label.setText(data.summary)
            self.status_label.setStyleSheet(f"color: {COLORS['subtext0']}; font-size: 12px;")
            self.status_label.setVisible(True)
        else:
            self.status_label.setVisible(False)

        # If JSON parse failed, show raw text
        if not data.results and data.raw_response:
            self.status_label.setText(data.raw_response[:1000])
            self.status_label.setVisible(True)
            return

        # Add best price card first (if not already in results)
        best_price_urls = set()
        if data.best_price and data.best_price.url:
            best_price_urls.add(data.best_price.url)
            card = ResearchResultCard(data.best_price, is_best_price=True)
            idx = self.results_layout.count() - 1  # before stretch
            self.results_layout.insertWidget(idx, card)

        # Add remaining result cards
        for result in data.results:
            if result.url and result.url in best_price_urls:
                continue  # already added as best price
            card = ResearchResultCard(result)
            idx = self.results_layout.count() - 1
            self.results_layout.insertWidget(idx, card)

        # Show recommendation
        if data.recommendation:
            self.recommendation_box.setText(
                f"Recommendation: {data.recommendation}"
            )
            self.recommendation_box.setVisible(True)
        else:
            self.recommendation_box.setVisible(False)

    def show_error(self, message):
        """Show error state."""
        self.status_label.setText(f"Error: {message}")
        self.status_label.setStyleSheet(
            f"color: {COLORS['red']}; font-size: 12px; font-style: italic;"
        )
        self.status_label.setVisible(True)

    def _clear_results(self):
        """Remove all result cards from the scroll area."""
        while self.results_layout.count() > 1:  # keep the stretch
            child = self.results_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
