# Currency Conversion for Research Results

## Problem
Research results from the ADK agent return prices in USD (or whatever the retailer uses), but users may be shopping in a different local currency (e.g. South African Rands). Seeing "$499" is not immediately useful when your budget is "R 8,000".

## Solution
Add a lightweight currency conversion layer to the Research tab. No AI needed — just a free exchange rate API + a currency selector dropdown.

---

## Design

### Currency Selector
- A small **QComboBox dropdown** at the top of the Research panel, next to the "Research Results" header
- 10 common currencies: USD, EUR, GBP, ZAR, AUD, CAD, JPY, INR, BRL, CNY
- Default: USD (no conversion needed)
- Persisted via `config.py` or simple file — remembers user's choice across sessions
- When changed, all visible result cards re-render their prices with the converted amount

### Price Display (on each ResearchResultCard)
- Show **original price** in the currency from the search result (e.g. `$499.00`)
- Below it (or next to it), show **converted price** in the selected local currency (e.g. `~ R 9,230`)
- Converted price styled slightly differently (smaller, dimmer) so it's clear which is the source price
- Example layout:
  ```
  $499.00          Amazon
  ~ R 9,230.00
  ```

### Exchange Rates
- Use a **free exchange rate API** — no API key required:
  - Primary: `https://open.er-api.com/v6/latest/USD` (free, no key, updates daily)
  - Fallback: `https://api.exchangerate-api.com/v4/latest/USD` (also free, no key)
- Fetch rates **once at app startup** (or once per research session) — cache in memory
- Rates are USD-based (1 USD = X of each currency), so converting is just multiplication
- If the fetch fails (offline, API down), just don't show converted prices — no crash

---

## Files to Change

### 1. New file: `currency.py`
Currency conversion utility module.

```python
"""Currency conversion for research results."""

import json
import urllib.request
from typing import Optional

# 10 common currencies with display info
CURRENCIES = {
    "USD": {"symbol": "$",  "name": "US Dollar"},
    "EUR": {"symbol": "\u20ac", "name": "Euro"},
    "GBP": {"symbol": "\u00a3", "name": "British Pound"},
    "ZAR": {"symbol": "R",  "name": "South African Rand"},
    "AUD": {"symbol": "A$", "name": "Australian Dollar"},
    "CAD": {"symbol": "C$", "name": "Canadian Dollar"},
    "JPY": {"symbol": "\u00a5", "name": "Japanese Yen"},
    "INR": {"symbol": "\u20b9", "name": "Indian Rupee"},
    "BRL": {"symbol": "R$", "name": "Brazilian Real"},
    "CNY": {"symbol": "\u00a5", "name": "Chinese Yuan"},
}

RATE_API_URL = "https://open.er-api.com/v6/latest/USD"
FALLBACK_API_URL = "https://api.exchangerate-api.com/v4/latest/USD"


class CurrencyConverter:
    """Fetches exchange rates and converts prices."""

    def __init__(self):
        self.rates: dict[str, float] = {}  # e.g. {"ZAR": 18.45, "EUR": 0.92, ...}
        self.local_currency: str = "USD"   # user's selected currency
        self._loaded = False

    async def load_rates(self):
        """Fetch current exchange rates from free API. Run once at startup."""
        import asyncio
        try:
            self.rates = await asyncio.to_thread(self._fetch_rates)
            self._loaded = True
            print(f"[CURRENCY] Loaded {len(self.rates)} exchange rates")
        except Exception as e:
            print(f"[CURRENCY] Failed to load rates: {e}")
            # Hardcode approximate fallback rates so it still works offline
            self.rates = {
                "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "ZAR": 18.5,
                "AUD": 1.55, "CAD": 1.37, "JPY": 150.0, "INR": 83.5,
                "BRL": 5.0, "CNY": 7.25,
            }
            self._loaded = True

    def _fetch_rates(self) -> dict:
        """Synchronous fetch (called via asyncio.to_thread)."""
        for url in [RATE_API_URL, FALLBACK_API_URL]:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "GeminiShop/1.0"})
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode())
                    return data.get("rates", {})
            except Exception:
                continue
        raise RuntimeError("All exchange rate APIs failed")

    def set_local_currency(self, code: str):
        """Set the user's local currency (e.g. 'ZAR')."""
        if code in CURRENCIES:
            self.local_currency = code

    def convert(self, price_str: str) -> Optional[str]:
        """Convert a USD price string to local currency.

        Args:
            price_str: Price like "$499.00" or "$1,299"

        Returns:
            Formatted local price like "~ R 9,230.50" or None if can't convert.
        """
        if not self._loaded or self.local_currency == "USD":
            return None

        # Parse the numeric value from the price string
        numeric = self._parse_price(price_str)
        if numeric is None:
            return None

        # Detect source currency from the price string
        source_rate = self._detect_source_rate(price_str)
        if source_rate is None:
            return None

        # Convert: source -> USD -> local
        usd_amount = numeric / source_rate
        local_rate = self.rates.get(self.local_currency, 0)
        if local_rate == 0:
            return None

        local_amount = usd_amount * local_rate
        symbol = CURRENCIES[self.local_currency]["symbol"]

        # Format with thousands separator
        if self.local_currency == "JPY":
            return f"~ {symbol}{local_amount:,.0f}"
        return f"~ {symbol}{local_amount:,.2f}"

    def _parse_price(self, price_str: str) -> Optional[float]:
        """Extract numeric value from a price string."""
        import re
        # Remove currency symbols, spaces, and keep digits/dots/commas
        cleaned = re.sub(r'[^\d.,]', '', price_str)
        if not cleaned:
            return None
        # Handle comma as thousands separator (not decimal)
        if ',' in cleaned and '.' in cleaned:
            cleaned = cleaned.replace(',', '')
        elif ',' in cleaned:
            # Could be thousands (1,299) or decimal (1,50) — assume thousands if >2 digits after comma
            parts = cleaned.split(',')
            if len(parts[-1]) == 2 and len(parts) == 2:
                cleaned = cleaned.replace(',', '.')  # European decimal
            else:
                cleaned = cleaned.replace(',', '')  # Thousands
        try:
            return float(cleaned)
        except ValueError:
            return None

    def _detect_source_rate(self, price_str: str) -> Optional[float]:
        """Detect the source currency from the price string and return its USD rate."""
        price_str = price_str.strip()
        # Check for known currency indicators
        if price_str.startswith('$') or 'USD' in price_str.upper():
            return 1.0
        if price_str.startswith('\u20ac') or 'EUR' in price_str.upper():
            return self.rates.get("EUR", 0.92)
        if price_str.startswith('\u00a3') or 'GBP' in price_str.upper():
            return self.rates.get("GBP", 0.79)
        if price_str.startswith('R ') or price_str.startswith('R') and price_str[1:2].isdigit():
            return self.rates.get("ZAR", 18.5)
        if price_str.startswith('A$'):
            return self.rates.get("AUD", 1.55)
        if price_str.startswith('C$'):
            return self.rates.get("CAD", 1.37)
        if price_str.startswith('\u00a5') or 'JPY' in price_str.upper():
            return self.rates.get("JPY", 150.0)
        if price_str.startswith('\u20b9') or 'INR' in price_str.upper():
            return self.rates.get("INR", 83.5)
        if price_str.startswith('R$'):
            return self.rates.get("BRL", 5.0)
        # Default: assume USD (most common in search results)
        return 1.0
```

### 2. Modify: `ui/research_panel.py`

**Add currency dropdown to ResearchPanel header:**
- QComboBox with 10 currencies next to "Research Results" label
- On change: re-render all cards with converted prices
- Pass `CurrencyConverter` instance to each `ResearchResultCard`

**Add converted price to ResearchResultCard:**
- Below the original price label, add a second label showing `~ R 9,230.00`
- Styled smaller and dimmer: `color: #9399b2; font-size: 12px;`
- Only shown when local currency != source currency

### 3. Modify: `main.py`
- Create `CurrencyConverter()` instance
- Call `loop.create_task(converter.load_rates())` at startup
- Pass converter to `MainWindow` or directly to `ResearchPanel`

### 4. Modify: `ui/main_window.py`
- Pass `CurrencyConverter` to `ResearchPanel.__init__()`
- Or: store on `MainWindow` and pass when creating the panel

---

## Implementation Order

1. Create `currency.py` with `CurrencyConverter` class
2. Update `ui/research_panel.py`:
   - Add currency QComboBox dropdown in header
   - Store converter reference, pass to cards
   - Add converted price label in `ResearchResultCard`
   - On dropdown change: clear and re-render cards with new currency
3. Update `main.py`: create converter, load rates, pass to UI
4. Update `ui/main_window.py`: pass converter to `ResearchPanel`

---

## Notes
- No new pip dependencies — uses `urllib.request` from stdlib
- Free API, no key needed, updates daily
- Hardcoded fallback rates if API fails (offline use)
- Currency choice persists in memory only for now (could save to config later)
- Price detection is best-effort from the price string format ($, R, etc.)
- If source currency can't be detected, assumes USD
