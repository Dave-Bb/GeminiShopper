"""ADK research agents package.

Phase 2a: single research_agent with Google Search
Phase 2b: swap to research_pipeline (parallel search + synthesizer)
"""

from agents.research_agent import research_agent

# The ADK bridge imports this. Swap to pipeline agent for Phase 2b.
root_agent = research_agent
