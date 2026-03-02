"""Scrollable list of tracked shopping items."""

import json
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame,
)
from PyQt6.QtCore import Qt


class ItemCard(QFrame):
    """A single item card showing product details."""

    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.item = item
        self.setObjectName("itemCard")
        self.setStyleSheet("""
            QFrame#itemCard {
                background-color: #2a2a3a;
                border-radius: 8px;
                padding: 10px;
                margin: 2px 4px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        # Top row: number + name
        top = QHBoxLayout()
        num_label = QLabel(f"#{self.item.id}")
        num_label.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 13px;")
        num_label.setFixedWidth(28)

        name_label = QLabel(self.item.name)
        name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
        name_label.setWordWrap(True)

        top.addWidget(num_label)
        top.addWidget(name_label, 1)
        layout.addLayout(top)

        # Price + site row
        info = QHBoxLayout()
        price_label = QLabel(self.item.price)
        price_label.setStyleSheet("color: #a6e3a1; font-size: 15px; font-weight: bold;")

        site_label = QLabel(self.item.site or "")
        site_label.setStyleSheet("color: #6c7086; font-size: 11px;")
        site_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        info.addWidget(price_label)
        info.addStretch()
        info.addWidget(site_label)
        layout.addLayout(info)

        # Details line
        details = self.item.details
        if details:
            detail_parts = [f"{k}: {v}" for k, v in details.items()]
            detail_text = " | ".join(detail_parts[:4])  # Show up to 4 details
            detail_label = QLabel(detail_text)
            detail_label.setStyleSheet("color: #9399b2; font-size: 11px;")
            detail_label.setWordWrap(True)
            layout.addWidget(detail_label)


class ItemListWidget(QWidget):
    """Scrollable container for item cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cards: list[ItemCard] = []
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # Header
        header = QLabel("Tracked Items")
        header.setStyleSheet(
            "color: #cdd6f4; font-size: 16px; font-weight: bold; padding: 8px 12px;"
        )
        outer.addWidget(header)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background-color: #1e1e2e; }
            QScrollBar:vertical {
                background: #1e1e2e; width: 8px;
            }
            QScrollBar::handle:vertical {
                background: #45475a; border-radius: 4px; min-height: 20px;
            }
        """)

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(4, 0, 4, 0)
        self._layout.setSpacing(6)
        self._layout.addStretch()  # Push items to top

        scroll.setWidget(self._container)
        outer.addWidget(scroll, 1)

        # Empty state
        self._empty_label = QLabel("No items yet.\nSay \"save this\" while viewing a product.")
        self._empty_label.setStyleSheet("color: #6c7086; font-size: 12px; padding: 20px;")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.insertWidget(0, self._empty_label)

    def add_item(self, item):
        """Add a new item card."""
        self._empty_label.hide()
        card = ItemCard(item)
        self._cards.append(card)
        # Insert before the stretch
        self._layout.insertWidget(self._layout.count() - 1, card)

    def remove_item(self, item_id: int):
        """Remove an item card by id and re-number remaining cards."""
        for card in self._cards:
            if card.item.id == item_id:
                self._cards.remove(card)
                self._layout.removeWidget(card)
                card.deleteLater()
                break

        if not self._cards:
            self._empty_label.show()

    def clear_all(self):
        """Remove all item cards."""
        for card in self._cards:
            self._layout.removeWidget(card)
            card.deleteLater()
        self._cards.clear()
        self._empty_label.show()
