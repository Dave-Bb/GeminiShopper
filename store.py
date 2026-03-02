"""Data store: Item model, ShoppingSession, CSV persistence."""

import csv
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from config import DATA_DIR


@dataclass
class Item:
    id: int
    name: str
    price: str
    price_numeric: float
    url: str
    site: str
    timestamp: str
    notes: str
    details_json: str

    @property
    def details(self) -> dict:
        try:
            return json.loads(self.details_json) if self.details_json else {}
        except json.JSONDecodeError:
            return {}

    def to_csv_row(self) -> list:
        return [
            self.id, self.name, self.price, self.price_numeric,
            self.url, self.site, self.timestamp, self.notes, self.details_json,
        ]

    def summary(self) -> str:
        return f"#{self.id}: {self.name} - {self.price} ({self.site})"

    def detailed_summary(self) -> str:
        lines = [self.summary()]
        if self.url:
            lines.append(f"  URL: {self.url}")
        details = self.details
        if details:
            for k, v in details.items():
                lines.append(f"  {k}: {v}")
        return "\n".join(lines)


@dataclass
class ShoppingSession:
    category: str
    name: str
    start_time: str
    csv_path: str
    items: list = field(default_factory=list)


CSV_HEADER = [
    "id", "name", "price", "price_numeric",
    "url", "site", "timestamp", "notes", "details_json",
]


def parse_price(price_str: str) -> float:
    """Extract numeric value from price strings like '$1,349.00'."""
    cleaned = re.sub(r"[^\d.]", "", price_str)
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


class DataStore:
    def __init__(self, data_dir: str = DATA_DIR):
        self.data_dir = data_dir
        self.current_session: Optional[ShoppingSession] = None
        os.makedirs(data_dir, exist_ok=True)

    def start_session(self, category: str, session_name: str = "") -> str:
        """Start a new shopping session. Creates a CSV file."""
        if self.current_session:
            self.end_session()

        now = datetime.now()
        name = session_name or category
        safe_name = re.sub(r"[^\w\-]", "_", name.lower())
        filename = f"{category}_{now.strftime('%Y-%m-%d')}_{safe_name}.csv"
        csv_path = os.path.join(self.data_dir, filename)

        self.current_session = ShoppingSession(
            category=category,
            name=name,
            start_time=now.isoformat(),
            csv_path=csv_path,
            items=[],
        )

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADER)

        return f"Started '{name}' session for {category}. Ready to track items!"

    def _ensure_session(self):
        """Auto-start a general session if none is active."""
        if not self.current_session:
            self.start_session("general")

    def save_item(
        self,
        name: str,
        price: str,
        url: str = "",
        site: str = "",
        details_json: str = "{}",
        notes: str = "",
    ) -> Item:
        """Save a product to the current session."""
        self._ensure_session()
        session = self.current_session

        item = Item(
            id=len(session.items) + 1,
            name=name,
            price=price,
            price_numeric=parse_price(price),
            url=url,
            site=site,
            timestamp=datetime.now().isoformat(),
            notes=notes,
            details_json=details_json,
        )
        session.items.append(item)

        with open(session.csv_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(item.to_csv_row())

        print(f"[STORE] Saved: {item.summary()}")
        return item

    def remove_item(self, identifier: str) -> tuple[str, Optional[int]]:
        """Remove an item by index or name substring. Returns (message, removed_id)."""
        if not self.current_session or not self.current_session.items:
            return "No items to remove.", None

        items = self.current_session.items
        target = None

        # Try as numeric index
        try:
            idx = int(identifier)
            target = next((item for item in items if item.id == idx), None)
        except ValueError:
            # Try as name substring (case-insensitive)
            identifier_lower = identifier.lower()
            target = next(
                (item for item in items if identifier_lower in item.name.lower()),
                None,
            )

        if not target:
            return f"Could not find item matching '{identifier}'.", None

        removed_id = target.id
        items.remove(target)

        # Re-number remaining items
        for i, item in enumerate(items, 1):
            item.id = i

        # Rewrite CSV
        self._rewrite_csv()

        return f"Removed '{target.name}' from the list.", removed_id

    def get_items(self, detailed: bool = False) -> str:
        """Return a text summary of all items in the current session."""
        if not self.current_session or not self.current_session.items:
            return "No items saved yet."

        items = self.current_session.items
        header = f"Shopping list ({self.current_session.name}) - {len(items)} item(s):\n"

        if detailed:
            lines = [item.detailed_summary() for item in items]
        else:
            lines = [item.summary() for item in items]

        return header + "\n".join(lines)

    def compare_items(self, id1: str, id2: str) -> str:
        """Compare two items by index or name substring."""
        if not self.current_session or len(self.current_session.items) < 2:
            return "Need at least 2 saved items to compare."

        item1 = self._find_item(id1)
        item2 = self._find_item(id2)

        if not item1:
            return f"Could not find item matching '{id1}'."
        if not item2:
            return f"Could not find item matching '{id2}'."

        lines = [
            f"Comparing #{item1.id} vs #{item2.id}:",
            f"",
            f"Item 1: {item1.name}",
            f"  Price: {item1.price}",
            f"  Site: {item1.site}",
        ]
        for k, v in item1.details.items():
            lines.append(f"  {k}: {v}")

        lines.extend([
            f"",
            f"Item 2: {item2.name}",
            f"  Price: {item2.price}",
            f"  Site: {item2.site}",
        ])
        for k, v in item2.details.items():
            lines.append(f"  {k}: {v}")

        # Price comparison
        if item1.price_numeric > 0 and item2.price_numeric > 0:
            diff = abs(item1.price_numeric - item2.price_numeric)
            cheaper = item1.name if item1.price_numeric < item2.price_numeric else item2.name
            lines.append(f"")
            lines.append(f"Price difference: ${diff:.2f} — {cheaper} is cheaper.")

        return "\n".join(lines)

    def end_session(self) -> str:
        """End the current session and return a summary."""
        if not self.current_session:
            return "No active session to end."

        session = self.current_session
        count = len(session.items)
        summary = f"Session '{session.name}' ended. {count} item(s) saved to {session.csv_path}"
        self.current_session = None
        return summary

    def _find_item(self, identifier: str) -> Optional[Item]:
        """Find an item by index or name substring."""
        if not self.current_session:
            return None
        items = self.current_session.items
        try:
            idx = int(identifier)
            return next((item for item in items if item.id == idx), None)
        except ValueError:
            identifier_lower = identifier.lower()
            return next(
                (item for item in items if identifier_lower in item.name.lower()),
                None,
            )

    def _rewrite_csv(self):
        """Rewrite the CSV file from the in-memory item list."""
        if not self.current_session:
            return
        with open(self.current_session.csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADER)
            for item in self.current_session.items:
                writer.writerow(item.to_csv_row())
