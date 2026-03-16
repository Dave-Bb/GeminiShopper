# Phase 2b: Enhanced Agent Team — Parallel Research Pipeline

> **Prerequisites:** Phase 2a complete (single `research_coordinator` agent works end-to-end).
> **References:** [ADK_REFERENCE.md](./ADK_REFERENCE.md) for ADK API details, [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md) Phase 2b section for original parallel architecture sketch.

---

## Goal

Replace the single `research_coordinator` agent with a **parallel agent team** that fans out to 4 specialist sub-agents simultaneously, then synthesizes everything into one unified result. One voice command ("research this") triggers all 4 searches at once.

---

## Architecture

```
research_pipeline (SequentialAgent)
│
├── 1. query_preparer (LlmAgent)
│      Normalises the user's query into a structured search plan.
│      output_key="search_plan"
│
├── 2. parallel_research (ParallelAgent) — all run at the same time
│      ├── price_searcher       → output_key="price_results"
│      ├── deal_hunter          → output_key="deal_results"
│      ├── review_summarizer    → output_key="review_results"
│      └── local_searcher       → output_key="local_results"
│
└── 3. synthesizer (LlmAgent)
       Reads all 4 output_keys → merges into final JSON
       output_key="final_research"
```

### Data Flow (via shared session state)
Each sub-agent writes to its own `output_key`. The synthesizer reads them all via `{price_results}`, `{deal_results}`, etc. in its instruction template. See [ADK_REFERENCE.md — Shared Session State](./ADK_REFERENCE.md#three-communication-mechanisms) and [ADK_REFERENCE.md — ParallelAgent](./ADK_REFERENCE.md#parallelagent).

---

## The 4 Specialist Agents

### 1. Price Searcher
**Purpose:** Find current prices across major retailers globally.

```python
price_searcher = Agent(
    name="price_searcher",
    model="gemini-2.5-flash",
    description="Searches for current product prices across major retailers",
    instruction="""You are a price comparison specialist.

Search for the product across major online retailers worldwide.
Include: Amazon, Best Buy, Walmart, Target, B&H Photo, Newegg, eBay.
Also check region-specific stores if the query implies a region.

Search query: {search_plan}

Return JSON:
{
    "prices": [
        {
            "title": "Product name as listed",
            "price": "$XX.XX",
            "retailer": "Store name",
            "url": "https://...",
            "availability": "In Stock / Out of Stock / Pre-order",
            "shipping": "Free shipping / $X.XX shipping"
        }
    ]
}

Rules:
- Sort by price, cheapest first
- Include 5-8 results max
- Use real URLs from search results
- Include the currency symbol as shown by the retailer
""",
    tools=[google_search],
    output_key="price_results",
)
```

### 2. Deal Hunter
**Purpose:** Find active deals, coupon codes, price history, and cashback offers.

```python
deal_hunter = Agent(
    name="deal_hunter",
    model="gemini-2.5-flash",
    description="Finds active deals, coupons, price history, and cashback offers",
    instruction="""You are a deal-finding specialist.

Search for active deals, coupon codes, and price history for the product.
Check: Slickdeals, RetailMeNot, Honey, CamelCamelCamel, Google Shopping deals,
Reddit r/deals and r/buildapcsales, cashback sites (Rakuten, TopCashback).

Search query: {search_plan}

Return JSON:
{
    "deals": [
        {
            "description": "What the deal is (e.g. '15% off with code SAVE15')",
            "code": "SAVE15 or empty string if no code needed",
            "source": "Where the deal was found",
            "url": "https://...",
            "expires": "Expiry date if known, or empty string"
        }
    ],
    "price_history": {
        "historical_low": "$XX.XX or empty string",
        "trend": "up / down / stable",
        "note": "Brief context, e.g. 'Was $50 cheaper during Black Friday 2025'"
    },
    "cashback": [
        {
            "site": "Rakuten",
            "percentage": "5% cashback",
            "url": "https://..."
        }
    ]
}

Rules:
- Only include deals that appear currently active
- If no deals found, return empty arrays — don't invent deals
- Price history is best-effort — if you can't find it, use empty strings
""",
    tools=[google_search],
    output_key="deal_results",
)
```

### 3. Review Summarizer
**Purpose:** Aggregate expert and user reviews into a quick pros/cons summary.

```python
review_summarizer = Agent(
    name="review_summarizer",
    model="gemini-2.5-flash",
    description="Aggregates product reviews from experts and users into a summary",
    instruction="""You are a product review analyst.

Search for expert reviews, YouTube reviews, Reddit opinions, and user ratings
for the product. Synthesize into a balanced summary.

Search query: {search_plan}

Return JSON:
{
    "overall_rating": "X.X/5 aggregate or empty string",
    "sentiment": "positive / mixed / negative",
    "pros": ["Pro 1", "Pro 2", "Pro 3"],
    "cons": ["Con 1", "Con 2", "Con 3"],
    "who_its_for": "Brief description of ideal buyer",
    "top_reviews": [
        {
            "source": "Tom's Guide / MKBHD / Reddit etc.",
            "rating": "X/10 or X/5",
            "url": "https://...",
            "one_liner": "One sentence summary of their verdict"
        }
    ]
}

Rules:
- Include 2-4 top reviews from different sources
- Pros and cons should be specific, not generic
- Be balanced — don't only show positive or negative
- "who_its_for" helps the user decide if it matches their needs
""",
    tools=[google_search],
    output_key="review_results",
)
```

### 4. Local Availability Searcher
**Purpose:** Find the product at region-specific retailers with local pricing.

```python
local_searcher = Agent(
    name="local_searcher",
    model="gemini-2.5-flash",
    description="Searches for product availability at region-specific local retailers",
    instruction="""You are a local shopping specialist.

Search for the product at region-specific online retailers.
If the query or product name contains a regional currency or retailer hint,
focus on that region. Otherwise, search broadly.

Key regional retailers by country:
- South Africa: Takealot, Makro, Incredible Connection, Loot, iStore, Evetech
- UK: Currys, Argos, John Lewis, Amazon UK
- Australia: JB Hi-Fi, Harvey Norman, Officeworks, Amazon AU
- India: Flipkart, Amazon India, Croma, Reliance Digital
- US: Already covered by price_searcher

Search query: {search_plan}

Return JSON:
{
    "region_detected": "South Africa / UK / Australia / India / Global",
    "local_results": [
        {
            "title": "Product name as listed locally",
            "price": "R 9,999 or local currency",
            "retailer": "Takealot",
            "url": "https://...",
            "availability": "In Stock / Ships in 3-5 days",
            "shipping": "Free delivery / R 99 delivery"
        }
    ]
}

Rules:
- Use the LOCAL currency for prices (ZAR, GBP, AUD, INR, etc.)
- Include 3-5 results from local retailers
- If no region can be detected, search a mix of global retailers
- Include shipping/delivery info when available
""",
    tools=[google_search],
    output_key="local_results",
)
```

---

## Query Preparer Agent

Normalises the raw user query into a clean search plan so all 4 agents search consistently.

```python
query_preparer = Agent(
    name="query_preparer",
    model="gemini-2.5-flash",
    description="Prepares and normalises a product search query for the research team",
    instruction="""You are a search query optimizer.

Take the user's research request and output a clean, specific product search query
that the other agents can use. Identify the product, category, and any constraints.

Return a single line of text — the optimized search query. No JSON, no explanation.
Examples:
- Input: "find this cheaper" + Product: Samsung Galaxy S24 Ultra → "Samsung Galaxy S24 Ultra 256GB price comparison buy online"
- Input: "best phones under $800" → "best smartphones under $800 2026 comparison"
- Input: "alternatives to AirPods Pro" → "alternatives to Apple AirPods Pro 2 wireless earbuds 2026"

Keep it concise. Include the year for freshness. Include key specs if known.
""",
    output_key="search_plan",
)
```

---

## Synthesizer Agent

Merges all parallel results into the final JSON that the UI renders.

```python
synthesizer = Agent(
    name="research_synthesizer",
    model="gemini-2.5-flash",
    description="Synthesizes all research results into a single actionable recommendation",
    instruction="""You have research results from 4 specialist agents:

**Price Results:** {price_results}
**Deal Results:** {deal_results}
**Review Results:** {review_results}
**Local Results:** {local_results}

Merge everything into ONE comprehensive JSON response:
{
    "summary": "2-3 sentence overview covering price, deals, and reviews",
    "recommendation": "Clear buying advice — where to buy, whether to wait, best value option",
    "results": [
        {
            "title": "Product name",
            "price": "$XX.XX",
            "retailer": "Store name",
            "url": "https://...",
            "snippet": "Key detail (e.g. 'Free shipping, arrives in 2 days')",
            "deal": "Active deal if any, or empty string",
            "rating": "X.X/5 or empty string"
        }
    ],
    "best_price": {
        "title": "Product name",
        "price": "$XX.XX",
        "retailer": "Cheapest retailer",
        "url": "https://..."
    },
    "deals_summary": "Brief: 'SAVE15 at RetailMeNot for 15% off. Rakuten has 5% cashback.'",
    "review_summary": "Brief: '4.5/5 overall. Praised for battery life, camera. Criticized for price.'",
    "price_trend": "up / down / stable",
    "local_note": "Brief: 'Available at Takealot for R 22,999 with free delivery.'"
}

Rules:
- Combine results from ALL sources — don't drop any
- Sort results by price (cheapest first), mixing global and local
- The "recommendation" should be opinionated and actionable
- Include the deals_summary, review_summary, and local_note fields — these help the UI show sections
- If any agent returned no results, just leave that section brief
- Return ONLY the JSON, no markdown fencing
""",
    output_key="final_research",
)
```

---

## Wiring It Together

### File: `agents/search_agents.py` (NEW)

Contains all 6 agent definitions above + the assembled pipeline:

```python
from google.adk.agents import Agent, ParallelAgent, SequentialAgent
from google.adk.tools import google_search

# ... (all agent definitions from above) ...

# Assemble pipeline
parallel_research = ParallelAgent(
    name="parallel_research",
    sub_agents=[price_searcher, deal_hunter, review_summarizer, local_searcher],
)

research_pipeline = SequentialAgent(
    name="research_pipeline",
    sub_agents=[query_preparer, parallel_research, synthesizer],
    description="Full product research: prepare → parallel search → synthesize",
)
```

### File: `agents/__init__.py` (MODIFY — one line change)

```python
# Phase 2a (current):
# from agents.research_agent import research_agent
# root_agent = research_agent

# Phase 2b (swap to this):
from agents.search_agents import research_pipeline
root_agent = research_pipeline
```

### Files that DON'T change
- `adk_bridge.py` — no changes needed. It imports `root_agent` and calls `runner.run_async()`. The pipeline is invisible to it.
- `tools.py` — no changes. Same `research_product` / `find_alternatives` / `get_research_results` tools.
- `session.py` — no changes.
- `main.py` — no changes.
- `signals.py` — no changes.

### UI changes (minor)

The synthesizer now returns extra fields (`deals_summary`, `review_summary`, `price_trend`, `local_note`) that could be displayed as sections in the Research panel. Optional enhancement:

In `ui/research_panel.py`, after the result cards, add summary sections:

```python
# In show_results(), after adding cards:
if data.get("deals_summary"):
    # Show deals section with pink accent
if data.get("review_summary"):
    # Show reviews section with yellow accent
if data.get("local_note"):
    # Show local availability section with blue accent
```

This is optional — the existing panel will still work because the core `results` and `best_price` JSON structure is unchanged.

### Updating `ResearchResults` dataclass (minor)

Add optional fields to `ResearchResults` in `adk_bridge.py`:

```python
@dataclass
class ResearchResults:
    # ... existing fields ...
    deals_summary: str = ""
    review_summary: str = ""
    price_trend: str = ""
    local_note: str = ""
```

And in `_parse_results()`, extract them:

```python
results.deals_summary = data.get("deals_summary", "")
results.review_summary = data.get("review_summary", "")
results.price_trend = data.get("price_trend", "")
results.local_note = data.get("local_note", "")
```

---

## Key ADK Patterns Used

| Pattern | ADK Concept | Reference |
|---------|-------------|-----------|
| Pipeline ordering | `SequentialAgent` | [ADK_REFERENCE.md — SequentialAgent](./ADK_REFERENCE.md#sequentialagent) |
| Concurrent search | `ParallelAgent` | [ADK_REFERENCE.md — ParallelAgent](./ADK_REFERENCE.md#parallelagent) |
| Data flow between agents | `output_key` + `{template}` | [ADK_REFERENCE.md — Shared Session State](./ADK_REFERENCE.md#a-shared-session-state-simplest) |
| Google Search grounding | `google_search` tool | [ADK_REFERENCE.md — Built-in tools](./ADK_REFERENCE.md#built-in-tools-via-integrations) |
| Each sub-agent is isolated | Separate `google_search` per agent | No `bypass_multi_tools_limit` needed — each agent has its own tool list |

### Why no `bypass_multi_tools_limit`?
Each sub-agent has `google_search` as its **only** tool. The limitation is per-agent, not per-pipeline. Since no single agent mixes `google_search` with custom tools, there's no conflict.

---

## Implementation Order

1. Create `agents/search_agents.py` with all 6 agents + pipeline
2. Swap `agents/__init__.py` to import `research_pipeline` as `root_agent`
3. Add new fields to `ResearchResults` dataclass in `adk_bridge.py`
4. Update `_parse_results()` to extract new fields
5. (Optional) Add summary sections to `ui/research_panel.py`
6. Test: "research iPhone 16 Pro" → should see results from 4 sources merged

## Testing

| Test | Expected |
|------|----------|
| "research iPhone 16 Pro" | Prices from 5+ retailers, deals if any, review summary, local availability |
| "find this cheaper" (on Takealot page showing ZAR price) | Global prices + Takealot/local store prices side by side |
| "find alternatives to AirPods Pro" | Comparable earbuds with prices, reviews, deals |
| Offline / API failure in one sub-agent | Other 3 still return results; synthesizer works with partial data |

## Cost Estimate

Each research query runs 6 LLM calls (1 preparer + 4 parallel + 1 synthesizer) on `gemini-2.5-flash`:
- ~$0.10/1M input tokens, ~$0.40/1M output tokens
- Each call: ~500 input tokens + ~500 output tokens ≈ negligible
- Google Search grounding: 4 calls per query
- **Estimated cost per research query: < $0.01**
- With $100 Google Cloud budget: **10,000+ research queries**

---

## Future Additions (Phase 2c+)

These agents can be added to the `ParallelAgent` later without changing the pipeline structure:

- **Price Watch Agent** — uses `DatabaseSessionService` to compare against previously saved items. "You saw this 2 weeks ago for R 500 less." See [ADK_REFERENCE.md — Memory](./ADK_REFERENCE.md#memory-cross-session).
- **Spec Comparator Agent** — triggered by a new `deep_compare` Live tool. Pulls specs for 2-3 saved items and produces a detailed comparison table.
- **Budget Advisor Agent** — given a budget ("I have R 15,000 for a laptop"), searches within constraints and ranks by value-for-money.
