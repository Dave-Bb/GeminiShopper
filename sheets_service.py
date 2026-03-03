"""Google Sheets / Drive operations and Gemini-based deduplication."""

import asyncio
import json
import os
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

from google import genai
from google.genai import types as genai_types
from googleapiclient.discovery import build

from sheets_auth import SheetsAuth
from store import Item

DEDUP_MODEL = "gemini-2.5-flash"

# Fixed columns (always present)
FIXED_HEADERS = ["#", "Name", "Price", "Merchant"]


def _extract_domain(url: str) -> str:
    """Extract clean domain from a URL. 'https://www.takealot.com/foo' → 'Takealot.com'"""
    if not url:
        return ""
    try:
        host = urlparse(url).hostname or ""
        # Strip 'www.' prefix
        if host.startswith("www."):
            host = host[4:]
        # Title-case the main part, keep TLD lowercase
        parts = host.rsplit(".", 1)
        if len(parts) == 2:
            return f"{parts[0].capitalize()}.{parts[1]}"
        return host.capitalize() if host else ""
    except Exception:
        return url


def _collect_detail_keys(items: list[Item]) -> list[str]:
    """Gather all unique detail keys across items, in a stable order."""
    seen = {}
    for item in items:
        for key in item.details:
            if key not in seen:
                seen[key] = len(seen)
    # Sort by first-seen order
    return sorted(seen.keys(), key=lambda k: seen[k])


def _pretty_header(key: str) -> str:
    """Convert a snake_case key to Title Case. 'focal_length' → 'Focal Length'"""
    return key.replace("_", " ").title()


@dataclass
class SheetInfo:
    """Represents a Google Sheet the user can sync to."""
    spreadsheet_id: str
    title: str
    url: str


# -- Formatting helpers (Sheets API batchUpdate requests) ------------------

def _header_format_requests(sheet_id: int, num_cols: int) -> list[dict]:
    """Return batchUpdate requests to style the header row + freeze it."""
    return [
        # Bold white text on dark blue background for header
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": num_cols,
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": {"red": 0.16, "green": 0.18, "blue": 0.24},
                        "textFormat": {
                            "bold": True,
                            "fontSize": 10,
                            "foregroundColor": {"red": 0.9, "green": 0.92, "blue": 0.96},
                        },
                        "horizontalAlignment": "CENTER",
                        "verticalAlignment": "MIDDLE",
                        "padding": {"top": 6, "bottom": 6, "left": 8, "right": 8},
                    }
                },
                "fields": "userEnteredFormat",
            }
        },
        # Freeze header row
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"frozenRowCount": 1},
                },
                "fields": "gridProperties.frozenRowCount",
            }
        },
        # Auto-resize columns to fit content
        {
            "autoResizeDimensions": {
                "dimensions": {
                    "sheetId": sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,
                    "endIndex": num_cols,
                }
            }
        },
    ]


def _alternating_row_requests(sheet_id: int) -> list[dict]:
    """Add alternating row colors (banded range)."""
    return [
        {
            "addBanding": {
                "bandedRange": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 0,
                    },
                    "rowProperties": {
                        "headerColor": {
                            "red": 0.16, "green": 0.18, "blue": 0.24,
                        },
                        "firstBandColor": {
                            "red": 0.95, "green": 0.95, "blue": 0.97,
                        },
                        "secondBandColor": {
                            "red": 1.0, "green": 1.0, "blue": 1.0,
                        },
                    },
                }
            }
        }
    ]


class SheetsService:
    """Manages Google Sheets read/write, Drive browsing, and dedup."""

    def __init__(self, auth: SheetsAuth):
        self.auth = auth
        self._sheets_api = None
        self._drive_api = None
        self._user_email: Optional[str] = None
        self._current_sheet: Optional[SheetInfo] = None
        self._gemini_client = None

    # -- Properties --------------------------------------------------------

    @property
    def current_sheet(self) -> Optional[SheetInfo]:
        return self._current_sheet

    @property
    def user_email(self) -> Optional[str]:
        return self._user_email

    # -- Lazy API init -----------------------------------------------------

    def _ensure_apis(self):
        if not self.auth.is_authenticated:
            raise RuntimeError("Not authenticated")
        creds = self.auth.credentials
        if not self._sheets_api:
            self._sheets_api = build("sheets", "v4", credentials=creds)
        if not self._drive_api:
            self._drive_api = build("drive", "v3", credentials=creds)

    def _ensure_gemini(self):
        if not self._gemini_client:
            api_key = os.environ.get("GOOGLE_API_KEY")
            if not api_key:
                raise RuntimeError("GOOGLE_API_KEY not set in environment")
            self._gemini_client = genai.Client(api_key=api_key)

    def reset(self):
        """Clear cached API objects (e.g. after sign-out)."""
        self._sheets_api = None
        self._drive_api = None
        self._user_email = None
        self._current_sheet = None

    # -- Drive / Account ---------------------------------------------------

    async def fetch_user_email(self) -> str:
        def _get():
            self._ensure_apis()
            about = self._drive_api.about().get(fields="user").execute()
            return about["user"]["emailAddress"]

        self._user_email = await asyncio.to_thread(_get)
        return self._user_email

    async def browse_sheets(self, query: str = "") -> list[SheetInfo]:
        """List the user's Google Sheets, optionally filtered by name."""
        def _list():
            self._ensure_apis()
            q = "mimeType='application/vnd.google-apps.spreadsheet' and trashed=false"
            if query.strip():
                safe_q = query.replace("'", "\\'")
                q += f" and name contains '{safe_q}'"
            results = self._drive_api.files().list(
                q=q,
                pageSize=20,
                fields="files(id, name, webViewLink)",
                orderBy="modifiedTime desc",
            ).execute()
            return [
                SheetInfo(
                    spreadsheet_id=f["id"],
                    title=f["name"],
                    url=f.get("webViewLink", ""),
                )
                for f in results.get("files", [])
            ]

        return await asyncio.to_thread(_list)

    # -- Sheet CRUD --------------------------------------------------------

    async def create_sheet(self, title: str) -> SheetInfo:
        """Create a new Google Sheet with a 'Products' tab (no data yet)."""
        def _create():
            self._ensure_apis()
            body = {
                "properties": {"title": title},
                "sheets": [{"properties": {"title": "Products"}}],
            }
            result = self._sheets_api.spreadsheets().create(body=body).execute()
            sid = result["spreadsheetId"]
            url = result.get(
                "spreadsheetUrl",
                f"https://docs.google.com/spreadsheets/d/{sid}",
            )
            return SheetInfo(spreadsheet_id=sid, title=title, url=url)

        sheet = await asyncio.to_thread(_create)
        self._current_sheet = sheet
        return sheet

    def select_sheet(self, sheet: SheetInfo):
        """Set the target sheet for syncing."""
        self._current_sheet = sheet

    # -- Read / Write / Sync -----------------------------------------------

    async def read_existing_items(self) -> list[dict]:
        """Read all rows from the 'Products' tab of the current sheet."""
        if not self._current_sheet:
            return []

        def _read():
            self._ensure_apis()
            result = self._sheets_api.spreadsheets().values().get(
                spreadsheetId=self._current_sheet.spreadsheet_id,
                range="Products!A:ZZ",
            ).execute()
            rows = result.get("values", [])
            if len(rows) <= 1:
                return []
            headers = rows[0]
            items = []
            for row in rows[1:]:
                item = {}
                for i, h in enumerate(headers):
                    item[h] = row[i] if i < len(row) else ""
                items.append(item)
            return items

        return await asyncio.to_thread(_read)

    async def sync_items(
        self, items: list[Item], ids_to_sync: list[int]
    ) -> int:
        """Write items to the current sheet with dynamic detail columns
        and nice formatting.

        Returns the number of rows written.
        """
        if not self._current_sheet:
            raise RuntimeError("No sheet selected")

        to_write = [it for it in items if it.id in ids_to_sync]
        if not to_write:
            return 0

        # Build dynamic headers from detail keys across all items
        detail_keys = _collect_detail_keys(to_write)
        headers = FIXED_HEADERS + [_pretty_header(k) for k in detail_keys]

        def _write():
            self._ensure_apis()
            sid = self._current_sheet.spreadsheet_id

            # Check if sheet already has data (append) or is empty (write fresh)
            existing = self._sheets_api.spreadsheets().values().get(
                spreadsheetId=sid, range="Products!A:A",
            ).execute()
            existing_rows = existing.get("values", [])
            is_empty = len(existing_rows) <= 1  # only header or nothing

            # Build data rows
            rows = []
            for item in to_write:
                details = item.details
                row = [
                    item.id,
                    item.name,
                    item.price,
                    _extract_domain(item.url) or item.site,
                ]
                for key in detail_keys:
                    row.append(details.get(key, ""))
                rows.append(row)

            num_cols = len(headers)
            col_letter = chr(ord("A") + num_cols - 1) if num_cols <= 26 else "Z"

            if is_empty:
                # Fresh sheet: write header + data
                all_rows = [headers] + rows
                self._sheets_api.spreadsheets().values().update(
                    spreadsheetId=sid,
                    range=f"Products!A1:{col_letter}{len(all_rows)}",
                    valueInputOption="RAW",
                    body={"values": all_rows},
                ).execute()

                # Apply formatting
                sheet_meta = self._sheets_api.spreadsheets().get(
                    spreadsheetId=sid,
                    fields="sheets.properties",
                ).execute()
                tab_id = sheet_meta["sheets"][0]["properties"]["sheetId"]

                fmt_requests = (
                    _header_format_requests(tab_id, num_cols)
                    + _alternating_row_requests(tab_id)
                )
                self._sheets_api.spreadsheets().batchUpdate(
                    spreadsheetId=sid,
                    body={"requests": fmt_requests},
                ).execute()
            else:
                # Existing sheet: append data rows only
                self._sheets_api.spreadsheets().values().append(
                    spreadsheetId=sid,
                    range=f"Products!A:{col_letter}",
                    valueInputOption="RAW",
                    insertDataOption="INSERT_ROWS",
                    body={"values": rows},
                ).execute()

            return len(rows)

        return await asyncio.to_thread(_write)

    # -- Gemini Deduplication ----------------------------------------------

    async def deduplicate(
        self, local_items: list[Item], existing_sheet_items: list[dict]
    ) -> list[int]:
        """Use Gemini to identify which local items are new (not duplicates).

        Returns a list of item IDs that should be synced.
        """
        if not existing_sheet_items:
            return [item.id for item in local_items]

        self._ensure_gemini()

        local_summaries = [
            {
                "id": item.id,
                "name": item.name,
                "price": item.price,
                "merchant": _extract_domain(item.url) or item.site,
            }
            for item in local_items
        ]

        sheet_summaries = [
            {
                "name": row.get("Name", ""),
                "price": row.get("Price", ""),
                "merchant": row.get("Merchant", row.get("Site", "")),
            }
            for row in existing_sheet_items
        ]

        prompt = (
            "You are a product deduplication assistant. Compare two lists of "
            "products and determine which items from the LOCAL list are "
            "genuinely NEW (not already present in the SHEET list).\n\n"
            "Two products are duplicates if they refer to the same product, "
            "even if names differ slightly (e.g. 'Apple MacBook Pro 14\" M3' "
            "vs 'MacBook Pro 14-inch M3'). Use the name, price, and "
            "merchant to make your judgment.\n\n"
            f"LOCAL ITEMS (candidates to sync):\n"
            f"{json.dumps(local_summaries, indent=2)}\n\n"
            f"EXISTING SHEET ITEMS:\n"
            f"{json.dumps(sheet_summaries, indent=2)}\n\n"
            "Return ONLY a JSON object with a single key 'new_ids' "
            "containing a list of integer IDs from the LOCAL list that are "
            "NOT duplicates of anything in the SHEET list."
        )

        def _call_gemini():
            response = self._gemini_client.models.generate_content(
                model=DEDUP_MODEL,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema={
                        "type": "OBJECT",
                        "properties": {
                            "new_ids": {
                                "type": "ARRAY",
                                "items": {"type": "INTEGER"},
                            }
                        },
                        "required": ["new_ids"],
                    },
                ),
            )
            return json.loads(response.text)

        try:
            result = await asyncio.to_thread(_call_gemini)
            return result.get("new_ids", [item.id for item in local_items])
        except Exception as e:
            print(f"[SHEETS_SERVICE] Deduplication failed: {e}")
            raise
