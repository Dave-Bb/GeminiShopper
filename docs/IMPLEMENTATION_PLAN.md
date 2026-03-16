# GeminiShop Phase 2: ADK-Powered Shopping Research Agents

## Implementation Plan

> **Goal:** Transform GeminiShop from a passive product recorder into an active shopping research assistant using Google ADK agent teams.
>
> **Companion doc:** [ADK_REFERENCE.md](./ADK_REFERENCE.md) — full ADK API reference with examples.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [What Changes, What Stays](#what-changes-what-stays)
3. [Phase 2a: Foundation](#phase-2a-foundation--adk-bridge--research-agent)
4. [Phase 2b: Agent Team](#phase-2b-agent-team--parallel-research)
5. [Phase 2c: Memory & Intelligence](#phase-2c-memory--intelligence)
6. [Phase 2d: UI Enhancements](#phase-2d-ui-enhancements--research-results-panel)
7. [File-by-File Changes](#file-by-file-changes)
8. [New Files](#new-files)
9. [Dependency Changes](#dependency-changes)
10. [Google Cloud Setup](#google-cloud-setup)
11. [Risk Assessment](#risk-assessment)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     GeminiShop Desktop App                       │
│                                                                  │
│  ┌──────────────────────────────────────┐  ┌──────────────────┐ │
│  │  Gemini Live Session (UNCHANGED)      │  │  UI Layer        │ │
│  │  Voice + Vision — the "front door"    │  │  PyQt6           │ │
│  │                                       │  │                  │ │
│  │  Existing tools:                      │  │  NEW:            │ │
│  │  - save_item                          │  │  - Research tab  │ │
│  │  - manage_session                     │  │  - Results cards │ │
│  │  - list_items                         │  │  - Clickable     │ │
│  │  - compare_items                      │  │    links         │ │
│  │  - remove_item                        │  │  - Price history │ │
│  │                                       │  │    badge         │ │
│  │  NEW dedicated tools (no tool limit!): │  │                  │ │
│  │  - research_product                    │  │                  │ │
│  │  - find_alternatives                   │  │                  │ │
│  └───────────────┬───────────────────────┘  └──────────────────┘ │
│                  │                                                │
│                  │ tool call: research_product(                   │
│                  │   query="best phones under $800",              │
│                  │   product_name="Samsung Galaxy S24")            │
│                  ▼                                                │
│  ┌──────────────────────────────────────────────────────────────┐│
│  │              ADK Research Bridge (NEW)                        ││
│  │              adk_bridge.py                                    ││
│  │                                                               ││
│  │  - Creates ADK Runner + SessionService                        ││
│  │  - Launches research pipeline async                           ││
│  │  - Returns results to Live session via tool response          ││
│  │  - Emits Qt signals for UI updates                            ││
│  └───────────────┬──────────────────────────────────────────────┘│
│                  │                                                │
│                  ▼                                                │
│  ┌──────────────────────────────────────────────────────────────┐│
│  │              ADK Agent Team                                   ││
│  │              agents/                                           ││
│  │                                                               ││
│  │  research_coordinator (LlmAgent - Gemini Flash)               ││
│  │  │                                                            ││
│  │  ├── product_extractor (LlmAgent)                             ││
│  │  │   Takes screenshot/product info → structured JSON          ││
│  │  │   output_key="product_info"                                ││
│  │  │                                                            ││
│  │  ├── price_scout (ParallelAgent)                              ││
│  │  │   ├── google_searcher    → output_key="google_results"     ││
│  │  │   ├── retailer_searcher  → output_key="retailer_results"   ││
│  │  │   └── deal_searcher      → output_key="deal_results"       ││
│  │  │                                                            ││
│  │  ├── deal_analyzer (LlmAgent)                                 ││
│  │  │   Reads all search results → best deals + recommendations  ││
│  │  │   output_key="analysis"                                    ││
│  │  │                                                            ││
│  │  └── memory_checker (LlmAgent)                                ││
│  │      Checks if user has seen similar products before           ││
│  │      Compares to saved items for price trends                  ││
│  │      output_key="memory_insights"                             ││
│  └──────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

---

## What Changes, What Stays

### STAYS THE SAME (zero risk to existing functionality)
- `session.py` — Gemini Live API connection, mic/screen loops, receive loop
- `audio.py` — PyAudio mic/speaker management
- `screen.py` — mss screen capture
- `config.py` — existing constants
- `store.py` — DataStore, Item, ShoppingSession, CSV persistence
- `sheets_auth.py` / `sheets_service.py` — Google Sheets integration
- `ui/overlay.py` — border/spinner overlays
- `ui/item_list.py` — sidebar item list
- `ui/session_panel.py` — session controls
- `ui/sheets_panel.py` — sheets tab
- `ui/confirm_dialog.py` — confirmation dialogs
- `ui/status_bar.py` — status bar

### MODIFIED (minimal, additive changes)
- `tools.py` — add new `RESEARCH_PRODUCT_TOOL` and `FIND_ALTERNATIVES_TOOL` definitions + handlers (no tool limit — add as many as needed)
- `prompts.py` — add instructions for when to offer/trigger research
- `signals.py` — add new signals for research events
- `ui/main_window.py` — add research results tab/panel
- `requirements.txt` — add `google-adk`
- `main.py` — initialize ADK bridge
- `.env` — optionally add Vertex AI config

### NEW FILES
- `agents/` — ADK agent definitions (see below)
- `adk_bridge.py` — bridge between Live session and ADK agents
- `ui/research_panel.py` — research results UI

---

## Phase 2a: Foundation — ADK Bridge + Research Agent

**Goal:** Get a single ADK agent callable from the Live session. User says "research this" → agent does a Google search → results appear in UI.

### Step 1: Install ADK and set up project structure

```
agents/
  __init__.py          # exports root research agent
  research_agent.py    # single research coordinator
  tools_adk.py         # ADK tool functions (search, analyze)
```

Add to `requirements.txt`:
```
google-adk>=1.0.0
```

### Step 2: Create the ADK bridge (`adk_bridge.py`)

This is the critical integration point. It:
- Lives in the main asyncio loop (same as Gemini Live session)
- Creates an `InMemorySessionService` + `Runner` for ADK agents
- Exposes an `async def research(query, product_info, screenshot)` method
- Emits Qt signals when results arrive

```python
# adk_bridge.py — conceptual structure

import asyncio
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from signals import AppSignals

class ADKBridge:
    """Bridge between Gemini Live session and ADK agent team."""

    def __init__(self, signals: AppSignals):
        self.signals = signals
        self.session_service = InMemorySessionService()
        self._setup_agents()
        self.runner = Runner(
            agent=self.root_agent,
            app_name="gemini_shop_research",
            session_service=self.session_service,
        )

    def _setup_agents(self):
        """Initialize the ADK agent team."""
        from agents import root_agent
        self.root_agent = root_agent

    async def research(self, query: str, product_info: dict = None) -> dict:
        """Run a research query through the ADK agent team.

        Called from handle_tool_call when manage_session(action="research").
        Returns structured results to be sent back as tool response.
        """
        # Create a new session for this research task
        session = await self.session_service.create_session(
            app_name="gemini_shop_research",
            user_id="local_user",
        )

        # Set initial state with product context
        # (state set via the content message, or pre-populated)

        # Package the query
        user_content = types.Content(
            role="user",
            parts=[types.Part(text=query)]
        )

        # Run the agent pipeline
        final_response = None
        async for event in self.runner.run_async(
            user_id="local_user",
            session_id=session.id,
            new_message=user_content,
        ):
            if event.is_final_response():
                final_response = event.content.parts[0].text

        # Emit signal for UI update
        results = {
            "query": query,
            "response": final_response,
            "product_info": product_info,
        }
        self.signals.research_complete.emit(results)

        return results
```

### Step 3: Add dedicated research tools to the Live session (`tools.py`)

There is **no tool limit** on the Live API (128 on Vertex AI, 512 on AI Studio), so we add
dedicated tools rather than overloading `manage_session`. This is cleaner and gives the LLM
better context about when to use each capability.

```python
# New tool definition in tools.py

RESEARCH_PRODUCT_TOOL = {
    "name": "research_product",
    "description": (
        "Research a product across the web. Searches multiple retailers for prices, "
        "finds deals and coupons, and checks reviews. Results appear in the Research tab. "
        "Call this when the user says 'research this', 'find this cheaper', 'compare prices', "
        "'where else can I buy this', 'are there deals on this', 'find me a good phone under $800'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "query": {
                "type": "STRING",
                "description": "Search query describing what to research (e.g. 'iPhone 16 Pro price comparison')",
            },
            "product_name": {
                "type": "STRING",
                "description": "Specific product name if researching a product visible on screen",
            },
            "max_price": {
                "type": "STRING",
                "description": "Maximum price budget if the user specified one (e.g. '$800')",
            },
        },
        "required": ["query"],
    },
}

FIND_ALTERNATIVES_TOOL = {
    "name": "find_alternatives",
    "description": (
        "Find alternative products similar to one the user is looking at. "
        "Call when the user says 'find alternatives', 'what else is like this', "
        "'show me similar products', 'anything comparable to this'."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "product_name": {
                "type": "STRING",
                "description": "The product to find alternatives for",
            },
            "category": {
                "type": "STRING",
                "description": "Product category (e.g. 'smartphones', 'laptops', 'headphones')",
            },
            "budget": {
                "type": "STRING",
                "description": "Budget range if specified (e.g. '$500-$800')",
            },
        },
        "required": ["product_name"],
    },
}

# Update ALL_TOOLS to include the new tools:
ALL_TOOLS = [{"function_declarations": [
    SAVE_ITEM_TOOL,
    MANAGE_SESSION_TOOL,
    LIST_ITEMS_TOOL,
    COMPARE_ITEMS_TOOL,
    REMOVE_ITEM_TOOL,
    RESEARCH_PRODUCT_TOOL,      # NEW
    FIND_ALTERNATIVES_TOOL,     # NEW
]}]
```

And the handler in `handle_tool_call`:

```python
elif name == "research_product":
    query = args.get("query", "")
    product_name = args.get("product_name", "")
    max_price = args.get("max_price", "")
    signals.research_started.emit(query)

    # Run ADK research in background (don't block the Live session)
    asyncio.create_task(adk_bridge.research(query, {
        "name": product_name,
        "max_price": max_price,
    }))

    return f"Researching '{query}'. Results will appear in the Research tab."

elif name == "find_alternatives":
    product_name = args.get("product_name", "")
    category = args.get("category", "")
    budget = args.get("budget", "")
    query = f"alternatives to {product_name} {category} {budget}".strip()
    signals.research_started.emit(query)

    asyncio.create_task(adk_bridge.research(query, {
        "name": product_name,
        "type": "alternatives",
    }))

    return f"Finding alternatives to '{product_name}'. Check the Research tab."
```

### Step 4: Create the first ADK agent (`agents/research_agent.py`)

Start simple — a single LlmAgent with Google Search:

```python
from google.adk.agents import Agent

def web_search(query: str) -> dict:
    """Search the web for product information, prices, and reviews.

    Args:
        query: Search query string (e.g., "iPhone 16 Pro price comparison")

    Returns:
        Dictionary with search results including titles, snippets, and URLs.
    """
    # Implementation: use google-search-results, or Vertex AI Search,
    # or SerpAPI, or Google Custom Search API
    pass

def format_results(results: str, original_query: str) -> dict:
    """Format raw search results into a structured comparison.

    Args:
        results: Raw search results text
        original_query: The user's original search query

    Returns:
        Dictionary with formatted product comparisons, prices, and links.
    """
    pass

root_agent = Agent(
    name="research_coordinator",
    model="gemini-2.0-flash",
    description="Coordinates product research across multiple sources",
    instruction="""You are a product research specialist for GeminiShop.

When given a product research query:
1. Use web_search to find prices, reviews, and availability
2. Use format_results to structure the findings
3. Return a concise summary with:
   - Top 3-5 results with prices and retailer names
   - Direct URLs to product pages
   - Any notable deals or price drops
   - Quick recommendation

Keep responses structured and actionable. Include URLs for every result.
""",
    tools=[web_search, format_results],
    output_key="research_results",
)
```

### Step 5: Update prompts.py

Add research instructions to the Live session system prompt:

```python
# Add to SYSTEM_PROMPT:
"""
## Research Mode
- You have dedicated research tools — use them freely, there is no tool limit.
- Call research_product when the user wants to:
  - Compare prices across retailers
  - Find deals or coupons
  - Check if something is a good price
  - Research a product category (e.g. "best phones under $800")
- Call find_alternatives when the user wants to:
  - See similar/comparable products
  - Explore options in a category
- Examples:
  - "Can you find this cheaper?" → research_product(query="[product name] price comparison")
  - "Research phones under $800" → research_product(query="best phones under $800", max_price="$800")
  - "Find me alternatives to this" → find_alternatives(product_name="[product on screen]")
  - "Where else can I buy this?" → research_product(query="[product name] buy online retailers")
  - "Are there any deals on this?" → research_product(query="[product name] deals coupons")
- After triggering research, briefly tell the user you're on it: "Looking into that now!"
- Results will appear in the Research tab — the user can see and click the links there.
"""
```

---

## Phase 2b: Agent Team — Parallel Research

**Goal:** Expand from single agent to a team with parallel search capabilities.

### Step 6: Create parallel search agents

```python
# agents/search_agents.py

from google.adk.agents import Agent, ParallelAgent, SequentialAgent

# --- Individual searchers (run in parallel) ---

google_searcher = Agent(
    name="google_price_searcher",
    model="gemini-2.0-flash",
    description="Searches Google for product prices and shopping results",
    instruction="""Search for the product price across major retailers.
Focus on: Amazon, Best Buy, Walmart, Target, B&H Photo, Newegg.
Return structured results with: retailer, price, URL, availability, shipping info.
Product to search: {product_query}""",
    tools=[web_search_google],
    output_key="google_results",
)

deal_searcher = Agent(
    name="deal_searcher",
    model="gemini-2.0-flash",
    description="Searches for deals, coupons, and price history",
    instruction="""Search for active deals, coupon codes, and price history.
Check sites like: CamelCamelCamel, Honey, Slickdeals, RetailMeNot.
Product to search: {product_query}
Return: current deals, historical low price, price trend (up/down/stable).""",
    tools=[web_search_deals],
    output_key="deal_results",
)

review_searcher = Agent(
    name="review_searcher",
    model="gemini-2.0-flash",
    description="Finds product reviews and ratings",
    instruction="""Search for expert and user reviews of the product.
Look for: YouTube reviews, tech blog reviews, Reddit opinions.
Product to search: {product_query}
Return: overall rating, pros, cons, and links to top 3 reviews.""",
    tools=[web_search_reviews],
    output_key="review_results",
)

# --- Parallel execution ---

parallel_research = ParallelAgent(
    name="parallel_research",
    sub_agents=[google_searcher, deal_searcher, review_searcher],
)

# --- Synthesis agent (runs after parallel research) ---

synthesizer = Agent(
    name="research_synthesizer",
    model="gemini-2.0-flash",
    description="Synthesizes research results into actionable recommendations",
    instruction="""You have research results from multiple sources:

**Price Results:** {google_results}
**Deal Results:** {deal_results}
**Review Results:** {review_results}

Synthesize into a clear recommendation:
1. BEST PRICE: cheapest option with retailer + URL
2. BEST VALUE: considering reviews + price
3. DEALS: any active deals or coupons
4. PRICE TREND: is now a good time to buy?
5. TOP REVIEWS: links to the best reviews

Format as structured JSON with this schema:
{
  "best_price": {"retailer": "", "price": "", "url": ""},
  "alternatives": [{"retailer": "", "price": "", "url": ""}],
  "deals": [{"description": "", "code": "", "source": ""}],
  "price_trend": "up|down|stable",
  "historical_low": "",
  "reviews": [{"source": "", "rating": "", "url": "", "summary": ""}],
  "recommendation": ""
}""",
    output_key="final_research",
    output_schema=ResearchResultSchema,  # enforce JSON structure
)

# --- Full pipeline ---

research_pipeline = SequentialAgent(
    name="research_pipeline",
    sub_agents=[parallel_research, synthesizer],
    description="Full product research: parallel search → synthesize → recommend"
)
```

### Step 7: Implement actual search tools

Options for web search (pick one based on budget/quality):

```python
# Option A: Google Custom Search API (free tier: 100 queries/day)
# Cost: Free for 100/day, then $5 per 1000 queries
# Setup: Create Custom Search Engine at https://cse.google.com

from googleapiclient.discovery import build

def web_search_google(query: str) -> dict:
    """Search Google for product listings and prices.

    Args:
        query: Product search query

    Returns:
        Dictionary with search results including titles, URLs, and snippets.
    """
    service = build("customsearch", "v1", developerKey=API_KEY)
    result = service.cse().list(q=query, cx=SEARCH_ENGINE_ID, num=10).execute()
    items = result.get("items", [])
    return {
        "status": "success",
        "results": [
            {"title": item["title"], "url": item["link"], "snippet": item["snippet"]}
            for item in items
        ]
    }


# Option B: Vertex AI Grounding with Google Search
# Cost: Included with Vertex AI, generous free tier
# Advantage: Built into ADK, no separate API needed

from google.adk.tools import google_search

# Just add to agent's tools list:
agent = Agent(tools=[google_search], ...)


# Option C: SerpAPI (most reliable for shopping results)
# Cost: 100 free searches/month, then $50/month
# Advantage: Returns structured shopping results, not just web results

import serpapi

def web_search_shopping(query: str) -> dict:
    """Search for product shopping results with prices.

    Args:
        query: Product search query

    Returns:
        Dictionary with shopping results including prices and retailers.
    """
    results = serpapi.search(q=query, engine="google_shopping", api_key=SERP_KEY)
    shopping = results.get("shopping_results", [])
    return {
        "status": "success",
        "results": [
            {
                "title": item["title"],
                "price": item.get("price"),
                "source": item.get("source"),
                "url": item.get("link"),
                "rating": item.get("rating"),
                "thumbnail": item.get("thumbnail"),
            }
            for item in shopping[:10]
        ]
    }
```

**Recommendation:** Start with **Option B (Vertex AI Grounding)** — it's built into ADK, uses your Google Cloud budget efficiently, and requires zero additional API setup.

---

## Phase 2c: Memory & Intelligence

**Goal:** Remember past sessions. Alert user to price changes. Learn preferences.

### Step 8: Add cross-session memory

```python
# In adk_bridge.py

from google.adk.memory import InMemoryMemoryService
# For production: from google.adk.memory import VertexAiMemoryBankService

class ADKBridge:
    def __init__(self, signals):
        self.memory_service = InMemoryMemoryService()
        # Later upgrade to:
        # self.memory_service = VertexAiMemoryBankService(
        #     project="your-project", location="us-central1"
        # )

    async def save_session_to_memory(self):
        """Called when a shopping session ends. Stores it for future recall."""
        if self.current_adk_session:
            await self.memory_service.add_session_to_memory(self.current_adk_session)

    async def research_with_memory(self, query, product_info):
        """Research that also checks past sessions."""
        # Memory agent checks if user has seen similar products
        memory_results = await self.memory_service.search_memory(
            f"products similar to {product_info.get('name', query)}"
        )
        # Pass memory context to research agents via state
        ...
```

### Step 9: Memory-aware agent

```python
memory_agent = Agent(
    name="memory_checker",
    model="gemini-2.0-flash",
    description="Checks user's shopping history for relevant context",
    instruction="""Check if the user has seen similar products before.
Compare current product with previously saved items.

Current product: {product_query}
Previously saved items: {saved_items_summary}

Report:
- Have they looked at this product/category before?
- If yes, what was the price then vs now?
- Any previously saved alternatives they should reconsider?
""",
    tools=[search_saved_items, search_memory_tool],
    output_key="memory_insights",
)
```

### Step 10: Price tracking intelligence

```python
def check_price_history(product_name: str, current_price: str, tool_context: ToolContext) -> dict:
    """Check if a product's price has changed since the user last saw it.

    Args:
        product_name: Name of the product to check
        current_price: Current price as shown on screen

    Returns:
        Dictionary with price history and trend information.
    """
    saved_items = tool_context.state.get("saved_items", [])
    matches = [item for item in saved_items if product_name.lower() in item["name"].lower()]

    if matches:
        old_price = matches[-1]["price"]
        # Compare prices...
        return {
            "previously_seen": True,
            "old_price": old_price,
            "current_price": current_price,
            "trend": "up" if current > old else "down",
            "difference": abs(current - old)
        }
    return {"previously_seen": False}
```

---

## Phase 2d: UI Enhancements — Research Results Panel

**Goal:** Display research results in the app with clickable links, price comparisons, and deal badges.

### Step 11: Research results panel (`ui/research_panel.py`)

```python
# ui/research_panel.py — conceptual structure

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea,
    QFrame, QHBoxLayout, QPushButton, QSizePolicy
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices


class ResearchResultCard(QFrame):
    """Single product result card with price, retailer, and clickable link."""

    def __init__(self, result: dict, parent=None):
        super().__init__(parent)
        self.result = result
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            ResearchResultCard {
                background: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 8px;
                padding: 12px;
            }
            ResearchResultCard:hover {
                border-color: #89b4fa;
            }
        """)

        layout = QVBoxLayout(self)

        # Product name
        name_label = QLabel(result.get("title", "Unknown Product"))
        name_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #cdd6f4;")
        name_label.setWordWrap(True)
        layout.addWidget(name_label)

        # Price + retailer row
        price_row = QHBoxLayout()
        price_label = QLabel(result.get("price", "N/A"))
        price_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #a6e3a1;")
        price_row.addWidget(price_label)

        retailer_label = QLabel(result.get("retailer", result.get("source", "")))
        retailer_label.setStyleSheet("color: #9399b2; font-size: 12px;")
        price_row.addWidget(retailer_label)
        price_row.addStretch()
        layout.addLayout(price_row)

        # Deal badge (if applicable)
        deal = result.get("deal")
        if deal:
            deal_label = QLabel(f"DEAL: {deal}")
            deal_label.setStyleSheet("""
                background: #f38ba8; color: #1e1e2e; padding: 2px 8px;
                border-radius: 4px; font-size: 11px; font-weight: bold;
            """)
            layout.addWidget(deal_label)

        # Price trend badge
        trend = result.get("price_trend")
        if trend:
            color = "#a6e3a1" if trend == "down" else "#f38ba8" if trend == "up" else "#9399b2"
            arrow = "↓" if trend == "down" else "↑" if trend == "up" else "→"
            trend_label = QLabel(f"{arrow} Price {trend}")
            trend_label.setStyleSheet(f"color: {color}; font-size: 11px;")
            layout.addWidget(trend_label)

        # Open link button
        url = result.get("url")
        if url:
            open_btn = QPushButton(f"Open on {result.get('retailer', 'website')} →")
            open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_btn.setStyleSheet("""
                QPushButton {
                    background: transparent; color: #89b4fa; border: none;
                    text-align: left; padding: 4px 0; font-size: 12px;
                }
                QPushButton:hover { color: #b4befe; text-decoration: underline; }
            """)
            open_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(url)))
            layout.addWidget(open_btn)


class ResearchPanel(QWidget):
    """Panel showing research results with product cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        # Header
        self.header = QLabel("Research Results")
        self.header.setStyleSheet("font-size: 16px; font-weight: bold; color: #cdd6f4;")
        layout.addWidget(self.header)

        # Status
        self.status_label = QLabel("Ask your assistant to research a product.")
        self.status_label.setStyleSheet("color: #9399b2; font-style: italic;")
        layout.addWidget(self.status_label)

        # Scrollable results area
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.results_container)
        layout.addWidget(self.scroll)

        # Recommendation summary
        self.recommendation = QLabel("")
        self.recommendation.setWordWrap(True)
        self.recommendation.setStyleSheet("""
            background: #313244; padding: 12px; border-radius: 8px;
            color: #cdd6f4; font-size: 13px;
        """)
        self.recommendation.setVisible(False)
        layout.addWidget(self.recommendation)

    def show_loading(self, query: str):
        """Show loading state while research is in progress."""
        self.status_label.setText(f"Researching: {query}...")
        self.status_label.setVisible(True)
        self.recommendation.setVisible(False)
        self._clear_results()

    def show_results(self, data: dict):
        """Display research results from ADK agents."""
        self.status_label.setVisible(False)
        self._clear_results()

        results = data.get("alternatives", [])
        best = data.get("best_price")

        if best:
            results.insert(0, {**best, "deal": "BEST PRICE"})

        for result in results:
            card = ResearchResultCard(result)
            self.results_layout.addWidget(card)

        # Show recommendation
        rec = data.get("recommendation", "")
        if rec:
            self.recommendation.setText(f"💡 {rec}")
            self.recommendation.setVisible(True)

    def _clear_results(self):
        while self.results_layout.count():
            child = self.results_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
```

### Step 12: Wire research panel into main window

Add a "Research" tab to the existing `QTabWidget`:

```python
# In ui/main_window.py — add to the tab widget setup

from ui.research_panel import ResearchPanel

# In __init__:
self.research_panel = ResearchPanel()
self.tab_widget.addTab(self.research_panel, "Research")

# Connect signals:
signals.research_started.connect(self.research_panel.show_loading)
signals.research_complete.connect(self.research_panel.show_results)
```

---

## File-by-File Changes

### Modified files

| File | Change | Complexity |
|------|--------|-----------|
| `requirements.txt` | Add `google-adk>=1.0.0` | Trivial |
| `signals.py` | Add `research_started`, `research_complete`, `research_error` signals | Small |
| `tools.py` | Add `RESEARCH_PRODUCT_TOOL`, `FIND_ALTERNATIVES_TOOL` definitions + handlers | Medium |
| `prompts.py` | Add research mode instructions to `SYSTEM_PROMPT` | Small |
| `main.py` | Initialize `ADKBridge`, pass to `GeminiSession` | Small |
| `session.py` | Pass `adk_bridge` reference, no other changes | Tiny |
| `ui/main_window.py` | Add Research tab, connect signals | Medium |
| `.env` | Add optional Vertex AI config | Trivial |
| `.gitignore` | No change needed | None |

### New files

| File | Purpose | Complexity |
|------|---------|-----------|
| `agents/__init__.py` | Export root research agent | Tiny |
| `agents/research_agent.py` | Research coordinator (LlmAgent) | Medium |
| `agents/search_agents.py` | Parallel search sub-agents | Medium |
| `agents/tools_adk.py` | ADK tool functions (web search, format) | Medium |
| `adk_bridge.py` | Bridge: Live session ↔ ADK agents | Large (critical) |
| `ui/research_panel.py` | Research results UI with cards + links | Medium |

---

## Dependency Changes

### requirements.txt additions
```
google-adk>=1.0.0
```

ADK pulls in its own deps. If using Vertex AI Search/Grounding, those are included. If using SerpAPI or Custom Search, add those separately.

### Optional additions (depending on search implementation)
```
# If using SerpAPI:
google-search-results>=2.4.0

# If using Vertex AI with database sessions:
aiosqlite>=0.20.0       # for DatabaseSessionService with SQLite
```

---

## Google Cloud Setup

### Required (if using Vertex AI Grounding for search)
1. Enable the **Vertex AI API** in your GCP project
2. Enable the **Custom Search API** (if going that route)
3. `gcloud auth application-default login`
4. Set in `.env`:
   ```
   GOOGLE_GENAI_USE_VERTEXAI=TRUE
   GOOGLE_CLOUD_PROJECT=your-project-id
   GOOGLE_CLOUD_LOCATION=us-central1
   ```

### Optional (for production-grade features)
- **Cloud SQL** or **Firestore** for persistent session storage
- **Vertex AI Memory Bank** for cross-session memory
- **Cloud Run** for deploying the research agents as a service

### Budget estimate ($100 Google Cloud budget)
- Gemini Flash: ~$0.10/1M input tokens → thousands of research queries
- Google Search grounding: generous free tier
- Vertex AI Search: free tier for low volume
- **Total for hackathon demo: likely < $5**

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| ADK adds latency to research | Medium | Low | Research runs async, doesn't block voice |
| Google Search results quality | Medium | Medium | Use shopping-specific queries, filter results |
| ADK version compatibility | Low | High | Pin version in requirements.txt |
| Exceeding Google Cloud budget | Low | Medium | Set budget alerts, use free tiers |
| UI complexity for research panel | Medium | Low | Start simple (text list), iterate |
| Breaking existing Live session | Very Low | Very High | Zero changes to session.py core loop |

### The key safety guarantee

The existing Gemini Live session core loop is **never modified**. New tools are *added* (not replacing existing ones — there is no tool limit to worry about). The ADK agents run as a completely separate system, invoked via these tool calls. If anything goes wrong with ADK, the worst case is: research doesn't work, but voice/vision/save still works perfectly.

---

## Implementation Order

### Recommended sequence

1. **`agents/tools_adk.py`** — implement web search tool (test standalone)
2. **`agents/research_agent.py`** — single research agent (test with `adk web`)
3. **`adk_bridge.py`** — bridge class with Runner + SessionService
4. **`signals.py`** — add research signals
5. **`tools.py`** + **`prompts.py`** — add `research_product` + `find_alternatives` tools + prompt instructions
6. **`main.py`** — wire up ADKBridge initialization
7. **`ui/research_panel.py`** — research results cards with clickable links
8. **`ui/main_window.py`** — add Research tab, connect signals
9. **Test end-to-end** — voice "research this phone" → results in UI → click link
10. **`agents/search_agents.py`** — expand to parallel search team
11. **Memory integration** — cross-session recall (Phase 2c)

### What to test at each step

| Step | Test |
|------|------|
| After 1-2 | `adk web` → chat → "research iPhone 16" → get results |
| After 3-6 | Run app → voice "research this" → see console output |
| After 7-8 | Run app → voice "research this" → see results in Research tab |
| After 9 | Click links → opens browser to product page |
| After 10 | Research returns results from 3 sources simultaneously |
| After 11 | "You saw this last week at $50 less" |

---

## Future Ideas (Post-Hackathon)

- **Browser extension** → auto-detect product pages, no screenshot needed
- **Price alerts** → agent monitors prices and notifies via desktop notification
- **Shopping list sharing** → export research results + saved items as shareable link
- **Voice shopping commands** → "buy the cheapest one" → opens retailer checkout page
- **Multi-language** → research in local retailers for international users
- **Receipt scanning** → photograph a receipt → extract items → track spending
- **Budget tracking** → "I have $500 for a phone" → agent filters within budget
