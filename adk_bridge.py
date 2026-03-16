"""Bridge between the Gemini Live session and Google Cloud Run research service.

Runs in the same asyncio event loop as the rest of the app (qasync).
Calls the Google Cloud Run deployed ADK research backend.

REQUIRED FOR HACKATHON: This app MUST use Google Cloud services.
The research agents are deployed to Cloud Run and called via HTTPS.
"""

import json
import traceback
import os
from dataclasses import dataclass, field
from typing import Optional

import keyring
import httpx

from signals import AppSignals


# ---------------------------------------------------------------------------
# Shared result dataclasses (used by bridge, tools, and UI)
# ---------------------------------------------------------------------------

@dataclass
class RetailerResult:
    """A single retailer/store result from research."""
    title: str
    price: str = ""
    retailer: str = ""
    url: str = ""
    snippet: str = ""
    deal: str = ""
    price_trend: str = ""
    rating: str = ""


@dataclass
class ResearchResults:
    """Complete research output from the ADK agent pipeline."""
    query: str
    product_name: str = ""
    summary: str = ""
    recommendation: str = ""
    results: list[RetailerResult] = field(default_factory=list)
    best_price: Optional[RetailerResult] = None
    raw_response: str = ""
    error: str = ""


# ---------------------------------------------------------------------------
# ADK Bridge
# ---------------------------------------------------------------------------

class ADKBridge:
    """Bridge between Gemini Live session tool calls and ADK agent pipeline."""

    def __init__(self, signals: AppSignals):
        """Initialize the ADK bridge.

        REQUIRED: CLOUD_RUN_URL environment variable must be set.
        This application MUST use Google Cloud services for the hackathon.

        Args:
            signals: Qt signals for UI updates
        """
        self.signals = signals

        # MANDATORY: Get Cloud Run URL
        self.cloud_url = os.environ.get("CLOUD_RUN_URL", "").strip()

        if not self.cloud_url:
            raise ValueError(
                "CLOUD_RUN_URL environment variable is required!\n"
                "This app MUST use Google Cloud Run for the hackathon.\n"
                "Please deploy the service using deploy.bat and set CLOUD_RUN_URL in your .env file."
            )

        # Load API key (still needed for Gemini Live API in desktop app)
        try:
            api_key = keyring.get_password("GeminiShop", "google_api_key")
            if api_key:
                os.environ["GOOGLE_API_KEY"] = api_key
                print("[ADK] Loaded API key from keyring")
            else:
                print("[ADK] WARNING: No API key found in keyring")
        except Exception as e:
            print(f"[ADK] WARNING: Failed to load API key: {e}")

        print(f"[ADK] Using Google Cloud Run backend: {self.cloud_url}")

        self._last_results: Optional[ResearchResults] = None
        self._research_counter = 0

    def update_api_key(self, new_api_key: str):
        """Update the API key used by ADK agents."""
        os.environ["GOOGLE_API_KEY"] = new_api_key
        print("[ADK] API key updated")

    async def research(self, query: str, product_info: dict = None) -> None:
        """Run a research query via Google Cloud Run service.

        Called via asyncio.create_task() from handle_tool_call so it runs
        in the background without blocking the Live session voice loop.
        Emits signals.research_complete when done.
        """
        self._research_counter += 1
        await self._research_cloud(query, product_info)

    async def _research_cloud(self, query: str, product_info: dict = None) -> None:
        """Research using the Cloud Run service."""
        try:
            product_name = product_info.get("name", "") if product_info else ""
            max_price = product_info.get("max_price", "") if product_info else ""
            research_type = product_info.get("type", "price_comparison") if product_info else "price_comparison"

            # Determine which endpoint to call
            if research_type == "alternatives":
                endpoint = f"{self.cloud_url}/alternatives"
                payload = {
                    "product_name": product_name or query,
                    "category": "",
                    "budget": max_price,
                }
            else:
                endpoint = f"{self.cloud_url}/research"
                payload = {
                    "query": query,
                    "product_name": product_name,
                    "max_price": max_price,
                }

            print(f"[ADK] Calling cloud service: {endpoint}")

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(endpoint, json=payload)
                response.raise_for_status()
                data = response.json()

            # Parse cloud response
            raw_text = data.get("raw_response", "")
            results = self._parse_results(query, product_name, raw_text)

            # Enhance with cloud response data if available
            if data.get("results"):
                results_data = data["results"]
                if isinstance(results_data, dict) and not results.summary:
                    results.summary = results_data.get("summary", "")
                    results.recommendation = results_data.get("recommendation", "")

            self._last_results = results
            self.signals.research_complete.emit(results)
            print(f"[ADK] Cloud research complete: {len(results.results)} results for '{query}'")

        except httpx.HTTPStatusError as e:
            error_msg = f"Cloud service returned error {e.response.status_code}: {e.response.text}"
            print(f"[ADK] {error_msg}")
            self._emit_error(query, product_info, error_msg)
        except httpx.RequestError as e:
            error_msg = f"Failed to reach cloud service: {e}"
            print(f"[ADK] {error_msg}")
            self._emit_error(query, product_info, error_msg)
        except Exception as e:
            error_msg = f"Cloud research error: {e}"
            print(f"[ADK] {error_msg}")
            traceback.print_exc()
            self._emit_error(query, product_info, error_msg)

    def _emit_error(self, query: str, product_info: dict, error_msg: str):
        """Emit error signals."""
        error_results = ResearchResults(
            query=query,
            product_name=product_info.get("name", "") if product_info else "",
            error=error_msg,
            summary=f"Research failed: {error_msg}",
        )
        self.signals.research_error.emit(error_msg)
        self.signals.research_complete.emit(error_results)

    def _parse_results(
        self, query: str, product_name: str, raw_text: str
    ) -> ResearchResults:
        """Parse the ADK agent's text response into structured ResearchResults."""
        results = ResearchResults(
            query=query,
            product_name=product_name,
            raw_response=raw_text,
        )

        try:
            text = raw_text.strip()
            # Strip markdown fencing if present
            if text.startswith("```"):
                text = text.split("\n", 1)[1] if "\n" in text else text[3:]
                if text.endswith("```"):
                    text = text[:-3]
                text = text.strip()
                if text.startswith("json"):
                    text = text[4:].strip()

            data = json.loads(text)

            results.summary = data.get("summary", "")
            results.recommendation = data.get("recommendation", "")

            for item in data.get("results", []):
                results.results.append(RetailerResult(
                    title=item.get("title", "Unknown"),
                    price=item.get("price", ""),
                    retailer=item.get("retailer", item.get("source", "")),
                    url=item.get("url", ""),
                    snippet=item.get("snippet", ""),
                    deal=item.get("deal", ""),
                    rating=item.get("rating", ""),
                ))

            best = data.get("best_price")
            if best:
                results.best_price = RetailerResult(
                    title=best.get("title", ""),
                    price=best.get("price", ""),
                    retailer=best.get("retailer", ""),
                    url=best.get("url", ""),
                )

        except (json.JSONDecodeError, KeyError, TypeError):
            results.summary = raw_text[:500] if raw_text else "No results returned."
            print("[ADK] Could not parse JSON response, using raw text")

        return results

    def get_last_results_summary(self) -> str:
        """Return a text summary of the most recent research.

        Called when the Live model needs to speak about research results,
        e.g. when user asks "what did you find?"
        """
        if not self._last_results:
            return "No research has been done yet."

        r = self._last_results
        if r.error:
            return f"Research for '{r.query}' failed: {r.error}"

        lines = [f"Research results for '{r.query}':"]
        if r.summary:
            lines.append(r.summary)
        if r.best_price:
            lines.append(
                f"Best price: {r.best_price.price} at {r.best_price.retailer}"
            )
        for i, item in enumerate(r.results[:5], 1):
            lines.append(f"{i}. {item.title} - {item.price} ({item.retailer})")
        if r.recommendation:
            lines.append(f"Recommendation: {r.recommendation}")

        return "\n".join(lines)
