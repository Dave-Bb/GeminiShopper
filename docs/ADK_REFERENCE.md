# Google ADK (Agent Development Kit) — Comprehensive Reference

> This document captures everything learned from the official ADK documentation.
> Use it as a reference when implementing ADK agents in the GeminiShop project.

---

## Table of Contents

1. [What is ADK?](#what-is-adk)
2. [Installation & Setup](#installation--setup)
3. [Agent Types](#agent-types)
4. [LLM Agents (Deep Dive)](#llm-agents-deep-dive)
5. [Workflow Agents](#workflow-agents)
6. [Custom Agents](#custom-agents)
7. [Multi-Agent Systems](#multi-agent-systems)
8. [Tools](#tools)
9. [Custom Tools & ToolContext](#custom-tools--toolcontext)
10. [MCP Tools](#mcp-tools)
11. [Skills](#skills)
12. [Sessions & State](#sessions--state)
13. [Memory (Cross-Session)](#memory-cross-session)
14. [Callbacks](#callbacks)
15. [Model Flexibility & Vertex AI](#model-flexibility--vertex-ai)
16. [Deployment](#deployment)
17. [Visual Builder](#visual-builder)
18. [Source Links](#source-links)

---

## What is ADK?

ADK is Google's open-source framework for building, orchestrating, and deploying AI agent systems. It provides:

- **Multi-agent composition** — hierarchical agent teams with delegation
- **Rich tool ecosystem** — custom functions, MCP, Google Search, code execution
- **Flexible orchestration** — deterministic workflows + LLM-driven dynamic routing
- **Streaming support** — bidirectional text/audio via Gemini Live API
- **Built-in evaluation** — test agent behavior systematically
- **Broad LLM support** — Gemini primary, but extensible to Claude, GPT, Llama, etc.
- **State management** — short-term (session) + long-term (memory)
- **Artifact management** — files, images, PDFs

**Supported languages:** Python, TypeScript, Go, Java

**Python package:** `pip install google-adk`

---

## Installation & Setup

```bash
pip install google-adk
```

### Project structure (Python)
```
parent_folder/
  my_agent/
    __init__.py    # exports root_agent
    agent.py       # agent definition
    .env           # API keys
```

### Environment variables (.env)
```bash
# Option A: Google AI Studio (simpler, free tier)
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_API_KEY=your_key_here

# Option B: Vertex AI (production, more models)
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your_project_id
GOOGLE_CLOUD_LOCATION=us-central1
# Then: gcloud auth application-default login
```

### Running
```bash
adk web            # Browser-based dev UI (chat, event inspection, traces)
adk run my_agent   # Terminal-based interaction
adk api_server     # Local FastAPI server for testing
```

---

## Agent Types

| Type | Engine | Deterministic? | Best For |
|------|--------|---------------|----------|
| **LlmAgent** | Language Model | No | Language tasks, dynamic decisions, tool use |
| **SequentialAgent** | Predefined logic | Yes | Ordered pipelines (A → B → C) |
| **ParallelAgent** | Predefined logic | Yes | Concurrent independent tasks |
| **LoopAgent** | Predefined logic | Yes | Iterative refinement until condition met |
| **Custom Agent** | Your code | Variable | Anything that doesn't fit the above |

All inherit from `BaseAgent`. Sub-agents can be any type — a SequentialAgent can contain LlmAgents, a custom agent can contain workflow agents, etc.

---

## LLM Agents (Deep Dive)

The primary agent type. Uses an LLM to reason, plan, and decide which tools to call.

### Full configuration

```python
from google.adk.agents import Agent  # or LlmAgent

agent = Agent(
    # --- Identity (required) ---
    name="product_researcher",              # unique ID, used for delegation
    model="gemini-2.0-flash",              # which LLM to use
    description="Researches product prices and reviews",  # OTHER agents read this for routing
    instruction="You are a product research specialist...",  # detailed behavior guidance

    # --- Tools ---
    tools=[search_web, get_price, my_toolset],  # functions, BaseTool, AgentTool, McpToolset

    # --- Output ---
    output_key="research_results",          # auto-save final response to session.state["research_results"]

    # --- Sub-agents (for delegation) ---
    sub_agents=[price_agent, review_agent],

    # --- LLM tuning ---
    generate_content_config=types.GenerateContentConfig(
        temperature=0.2,                   # 0.0 = deterministic, 1.0 = creative
        max_output_tokens=2048,
        top_p=0.95,
        safety_settings=[...],
    ),

    # --- Context ---
    include_contents='default',            # 'default' = gets history, 'none' = stateless

    # --- Schemas ---
    input_schema=MyInputSchema,            # enforce input structure (JSON)
    output_schema=MyOutputSchema,          # enforce output structure (JSON)

    # --- Planning ---
    planner=BuiltInPlanner(thinking_budget=1024),  # or PlanReActPlanner()

    # --- Callbacks ---
    before_model_callback=my_guardrail,
    after_model_callback=my_logger,
    before_agent_callback=my_setup,
    after_agent_callback=my_cleanup,

    # --- Code execution ---
    code_executor=my_executor,             # execute code blocks from LLM responses
)
```

### Instruction design best practices

- Be clear and specific. Avoid ambiguity.
- Use Markdown for complex instructions.
- Include examples for specialized output formats (few-shot).
- Explain *when* and *why* to use each tool.
- Use `{variable}` templates to inject state: `"User prefers {user:temp_unit}"`
- Use `{var?}` syntax for optional state vars (won't error if missing).
- For literal curly braces (JSON in instructions), use `InstructionProvider` function instead.

### Dynamic instructions via InstructionProvider

```python
from google.adk.agents.readonly_context import ReadonlyContext

def my_instruction_provider(context: ReadonlyContext) -> str:
    user_name = context.state.get("user:name", "shopper")
    return f'Help {user_name} find products. Output JSON: {{"product": "...", "price": 0}}'

agent = Agent(instruction=my_instruction_provider, ...)
```

---

## Workflow Agents

Deterministic orchestrators — no LLM involved in the flow control itself.

### SequentialAgent

Runs sub-agents one after another. They share the same `InvocationContext` and `session.state`.

```python
from google.adk.agents import SequentialAgent

pipeline = SequentialAgent(
    name="research_pipeline",
    sub_agents=[
        product_extractor,    # output_key="product_info"
        price_researcher,     # reads {product_info}, output_key="price_data"
        recommendation_agent, # reads {product_info} and {price_data}
    ],
    description="Extract → Research → Recommend pipeline"
)
```

**Data flow pattern:** Each agent writes to state via `output_key`, next agent reads via `{key}` templates.

### ParallelAgent

Runs sub-agents concurrently. Each gets isolated execution branches but shared `session.state`.

```python
from google.adk.agents import ParallelAgent, SequentialAgent

# Fan out for parallel research, then gather
overall = SequentialAgent(
    name="research_and_synthesize",
    sub_agents=[
        ParallelAgent(
            name="multi_source_research",
            sub_agents=[amazon_searcher, ebay_searcher, google_searcher]
        ),
        synthesizer_agent  # reads state["amazon_results"], state["ebay_results"], etc.
    ]
)
```

**Important:** Sub-agents should write to *distinct* state keys to avoid race conditions.

### LoopAgent

Repeats sub-agents until `max_iterations` or a sub-agent signals `escalate=True`.

```python
from google.adk.agents import LoopAgent

refinement_loop = LoopAgent(
    name="quality_loop",
    sub_agents=[draft_agent, critic_agent],
    max_iterations=3
)
```

**Termination:** Critic can call a tool that sets `tool_context.actions.escalate = True` to break the loop early.

---

## Custom Agents

Inherit from `BaseAgent`, implement `_run_async_impl`. Full control over execution.

```python
from google.adk.agents import BaseAgent, LlmAgent, LoopAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event
from typing import AsyncGenerator

class SmartShoppingAgent(BaseAgent):
    product_analyzer: LlmAgent
    price_loop: LoopAgent

    def __init__(self, name, product_analyzer, price_searcher, price_validator, ...):
        price_loop = LoopAgent(
            name="price_validation_loop",
            sub_agents=[price_searcher, price_validator],
            max_iterations=3
        )
        super().__init__(
            name=name,
            product_analyzer=product_analyzer,
            price_loop=price_loop,
            sub_agents=[product_analyzer, price_loop]
        )

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        # Step 1: Analyze the product
        async for event in self.product_analyzer.run_async(ctx):
            yield event

        # Step 2: Check if we need price research
        product_info = ctx.session.state.get("product_info", {})
        if product_info.get("needs_research"):
            # Step 3: Run price research loop
            async for event in self.price_loop.run_async(ctx):
                yield event
```

### When to use custom agents
- Conditional logic (different sub-agents based on runtime conditions)
- Complex state management
- External API calls in the orchestration layer
- Dynamic agent selection
- Patterns that don't fit Sequential/Parallel/Loop

---

## Multi-Agent Systems

### Three communication mechanisms

#### A. Shared Session State (simplest)
```python
# Agent A writes
agent_a = Agent(name="A", output_key="extracted_product", ...)

# Agent B reads via template
agent_b = Agent(name="B", instruction="Research this product: {extracted_product}", ...)
```

#### B. LLM-Driven Delegation (Agent Transfer)
The LLM autonomously decides to route to a sub-agent based on `description` fields.

```python
coordinator = Agent(
    name="coordinator",
    instruction="Route price questions to PriceScout, review questions to ReviewFinder.",
    sub_agents=[price_scout, review_finder]  # LLM reads their descriptions
)
# LLM generates: transfer_to_agent(agent_name='PriceScout')
# Framework intercepts and switches execution
```

**Requirements:**
- Clear `instruction` on the parent about when to delegate
- Distinct `description` on each sub-agent
- Sub-agents must be in the `sub_agents` list

#### C. AgentTool (explicit invocation)
Wrap any agent as a callable tool. Parent stays in control.

```python
from google.adk.tools import AgentTool

research_tool = AgentTool(agent=research_agent)
coordinator = Agent(
    name="coordinator",
    tools=[research_tool],  # LLM calls it like a function
    instruction="Use the research_agent tool when the user asks for price comparison."
)
```

### Common patterns

| Pattern | Structure | Example |
|---------|-----------|---------|
| **Coordinator/Dispatcher** | LlmAgent + sub-agents | Help desk routing |
| **Sequential Pipeline** | SequentialAgent | Extract → Research → Recommend |
| **Parallel Fan-Out/Gather** | ParallelAgent → aggregator | Search 3 stores at once, then compare |
| **Generator-Critic** | SequentialAgent: gen + reviewer | Draft → Review for quality |
| **Iterative Refinement** | LoopAgent: refiner + critic | Improve until quality threshold |
| **Hierarchical Decomposition** | Multi-level tree | Complex problems → recursive sub-tasks |

---

## Tools

Tools are Python functions that give agents capabilities beyond text generation.

### How agents use tools (the cycle)
1. **Reasoning** — LLM analyzes instructions, history, user request
2. **Selection** — LLM chooses tools based on function name + docstring
3. **Invocation** — LLM generates arguments, framework executes function
4. **Observation** — Agent receives tool output
5. **Finalization** — Agent incorporates results into response

### Function tools (simplest)

```python
def search_product(query: str, max_results: int = 5) -> dict:
    """Search for products across multiple retailers.

    Args:
        query: Product search query (e.g., "iPhone 16 Pro Max")
        max_results: Maximum number of results to return

    Returns:
        Dictionary with 'status' and 'results' keys
    """
    # Your implementation
    return {"status": "success", "results": [...]}

agent = Agent(tools=[search_product], ...)
```

**Critical:** The docstring is what the LLM reads to decide when/how to call the tool. Make it clear and descriptive.

### Built-in tools (via integrations)
- Google Search (grounding)
- Code Execution
- Vertex AI Search
- RAG Engine
- Many more via the integrations catalog

---

## Custom Tools & ToolContext

Add `tool_context: ToolContext` parameter to any tool function for advanced capabilities.

```python
from google.adk.tools import ToolContext

def save_and_research(product_name: str, price: str, tool_context: ToolContext) -> dict:
    """Save a product and optionally trigger research.

    Args:
        product_name: Name of the product
        price: Current price as string
    """
    # 1. Read/write session state
    saved_items = tool_context.state.get("saved_items", [])
    saved_items.append({"name": product_name, "price": price})
    tool_context.state["saved_items"] = saved_items

    # 2. Read user preferences (persists across sessions with DB backend)
    auto_research = tool_context.state.get("user:auto_research", False)

    # 3. Transfer to another agent
    if auto_research:
        tool_context.actions.transfer_to_agent = "price_researcher"
        return {"status": "saved", "message": "Transferring to price research..."}

    # 4. Skip LLM summarization (return directly to user)
    tool_context.actions.skip_summarization = True

    # 5. Escalate (exit a LoopAgent)
    # tool_context.actions.escalate = True

    # 6. Artifacts
    # tool_context.save_artifact("report.pdf", pdf_bytes)
    # data = tool_context.load_artifact("report.pdf")
    # files = tool_context.list_artifacts()

    # 7. Memory search
    # results = tool_context.search_memory("previous phone purchases")

    return {"status": "saved", "item_count": len(saved_items)}
```

### ToolContext capabilities summary

| Capability | API | Purpose |
|-----------|-----|---------|
| Read state | `tool_context.state.get(key)` | Access session/user/app state |
| Write state | `tool_context.state[key] = val` | Modify state (auto-captured in events) |
| Transfer agent | `tool_context.actions.transfer_to_agent = "name"` | Hand off to another agent |
| Escalate | `tool_context.actions.escalate = True` | Exit loops, signal inability |
| Skip summarization | `tool_context.actions.skip_summarization = True` | Bypass LLM post-processing |
| Save artifact | `tool_context.save_artifact(name, data)` | Persist files/binary data |
| Load artifact | `tool_context.load_artifact(name)` | Retrieve artifacts |
| Search memory | `tool_context.search_memory(query)` | Query long-term memory |

---

## MCP Tools

ADK can act as an MCP (Model Context Protocol) client, consuming tools from any MCP server.

```python
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import SseConnectionParams, StdioConnectionParams

# Option A: Local process (stdio)
tools = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command='npx',
            args=["-y", "@modelcontextprotocol/server-filesystem", "/path/to/dir"],
        ),
    ),
)

# Option B: Remote server (SSE/HTTP)
tools = McpToolset(
    connection_params=SseConnectionParams(
        url="https://my-mcp-server.run.app/sse",
        headers={"Authorization": "Bearer token"}
    ),
)

agent = Agent(model='gemini-2.0-flash', tools=[tools], ...)
```

### Important for production
- Use **synchronous** agent definition (not async) for deployment
- Manage MCP connection cleanup explicitly when not using `adk web`
- Use `tool_filter` to restrict which MCP tools are exposed

---

## Skills

Modular instruction packages loaded from files. Experimental (Python v1.25.0+).

### File structure
```
my_agent/
  skills/
    price_comparison/
      SKILL.md          # required: frontmatter + instructions
      references/       # extended guides
      assets/           # schemas, templates
```

### SKILL.md format
```markdown
---
name: price-comparison
description: Compare product prices across multiple retailers
---

## Instructions
1. Extract the product name from the user's request
2. Search each retailer for matching products
3. Return a comparison table with prices, shipping, and ratings
```

### Loading skills
```python
from google.adk.skills import load_skill_from_dir
from google.adk.tools import skill_toolset

skill = load_skill_from_dir(Path(__file__).parent / "skills" / "price_comparison")
toolset = skill_toolset.SkillToolset(skills=[skill])
agent = Agent(tools=[toolset], ...)
```

---

## Sessions & State

### Session = one conversation thread

```python
from google.adk.sessions import InMemorySessionService

session_service = InMemorySessionService()

# Create a session
session = await session_service.create_session(
    app_name="gemini_shop",
    user_id="user_123"
)
# session.id, session.events, session.state, session.last_update_time
```

### Session service options

| Service | Persistence | Use Case |
|---------|------------|----------|
| `InMemorySessionService` | None (lost on restart) | Dev/testing |
| `DatabaseSessionService` | SQLite/PostgreSQL/MySQL | Self-hosted |
| `VertexAiSessionService` | Google Cloud managed | Production |

```python
# SQLite (local, persistent)
from google.adk.sessions import DatabaseSessionService
session_service = DatabaseSessionService(db_url="sqlite+aiosqlite:///./shop_data.db")

# Vertex AI (cloud, managed)
from google.adk.sessions import VertexAiSessionService
session_service = VertexAiSessionService(project="my-project", location="us-central1")
```

### State prefixes

| Prefix | Scope | Persists? | Example |
|--------|-------|-----------|---------|
| *(none)* | Current session only | With DB/Vertex | `"cart_items"` |
| `user:` | All sessions for this user | Yes (DB/Vertex) | `"user:preferred_currency"` |
| `app:` | All users, all sessions | Yes (DB/Vertex) | `"app:supported_retailers"` |
| `temp:` | Current invocation only | Never | `"temp:intermediate_result"` |

### Writing state (three safe methods)

```python
# 1. output_key (auto-save agent response)
agent = Agent(output_key="research_result", ...)

# 2. EventActions (explicit multi-key updates)
from google.adk.events import Event, EventActions
actions = EventActions(state_delta={
    "task_status": "active",
    "user:login_count": count + 1,
})
event = Event(invocation_id="...", author="system", actions=actions)
await session_service.append_event(session, event)

# 3. ToolContext/CallbackContext (inside tools/callbacks — recommended)
def my_tool(query: str, tool_context: ToolContext):
    tool_context.state["last_query"] = query  # auto-captured
```

**NEVER** modify `session.state` directly on a retrieved session — bypasses persistence.

### Instruction templates with state

```python
agent = Agent(
    instruction="User prefers {user:currency}. They have {cart_count} items in cart.",
    ...
)
# Framework auto-replaces {user:currency} with session.state["user:currency"]
```

---

## Memory (Cross-Session)

Unlike session state (single conversation), Memory is a **searchable archive across ALL past conversations**.

### Interface
```python
from google.adk.memory import InMemoryMemoryService  # dev
# or: from google.adk.memory import VertexAiMemoryBankService  # production

memory_service = InMemoryMemoryService()

# Store a completed session into long-term memory
await memory_service.add_session_to_memory(session)

# Search across all stored sessions
results = await memory_service.search_memory(query="previous phone purchases")
```

### Built-in memory tools for agents
- **`PreloadMemoryTool`** — auto-retrieves relevant memory at conversation start
- **`LoadMemory`** — agent decides when to search memory

### Production: VertexAiMemoryBankService
- Semantic search via LLM (not just keyword matching)
- Requires Google Cloud Project + Agent Engine instance
- Persistent, scalable

### Use case for GeminiShop
"You looked at this phone last week and it was $50 cheaper" — the agent can recall past sessions and compare prices over time.

---

## Callbacks

Six lifecycle hooks. Each uses a **gatekeeper pattern**: return `None` to proceed, return a value to override.

### All callback types

```python
from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types

# --- Before Agent ---
def before_agent(callback_context: CallbackContext) -> types.Content | None:
    """Fires before agent starts. Return Content to skip agent entirely."""
    if callback_context.state.get("maintenance_mode"):
        return types.Content(parts=[types.Part(text="System is under maintenance.")])
    return None  # proceed normally

# --- After Agent ---
def after_agent(callback_context: CallbackContext) -> types.Content | None:
    """Fires after agent completes. Return Content to replace output."""
    return None

# --- Before Model ---
def before_model(callback_context: CallbackContext, llm_request) -> types.LlmResponse | None:
    """Fires before LLM call. Return LlmResponse to skip LLM entirely."""
    # Use for: guardrails, caching, injecting few-shot examples
    user_msg = llm_request.contents[-1].parts[0].text if llm_request.contents else ""
    if "BLOCKED_WORD" in user_msg:
        return types.LlmResponse(...)  # return cached/blocked response
    return None

# --- After Model ---
def after_model(callback_context: CallbackContext, llm_response) -> types.LlmResponse | None:
    """Fires after LLM response. Return LlmResponse to replace it."""
    return None

# --- Before Tool ---
def before_tool(callback_context: CallbackContext, tool_name: str, args: dict) -> dict | None:
    """Fires before tool execution. Return dict to skip tool and use as result."""
    return None

# --- After Tool ---
def after_tool(callback_context: CallbackContext, tool_name: str, result: dict) -> dict | None:
    """Fires after tool completes. Return dict to replace result."""
    return None

agent = Agent(
    before_agent_callback=before_agent,
    after_agent_callback=after_agent,
    before_model_callback=before_model,
    after_model_callback=after_model,
    before_tool_callback=before_tool,
    after_tool_callback=after_tool,
    ...
)
```

### Practical uses
- **Caching**: `before_model` returns cached response for repeated queries
- **Guardrails**: `before_model` blocks harmful/irrelevant input
- **Logging**: `after_model` / `after_tool` log all interactions
- **Validation**: `before_tool` validates arguments before execution
- **Cost tracking**: `after_model` tracks token usage
- **State setup**: `before_agent` initializes required state

---

## Model Flexibility & Vertex AI

ADK isn't locked to Gemini. Multiple model providers are supported:

### Direct Gemini
```python
agent = Agent(model="gemini-2.0-flash", ...)
agent = Agent(model="gemini-2.5-flash", ...)
```

### Via LiteLLM (100+ models)
```python
from google.adk.models.lite_llm import LiteLlm

agent = Agent(model=LiteLlm(model="openai/gpt-4o"), ...)
agent = Agent(model=LiteLlm(model="anthropic/claude-3-5-sonnet"), ...)
agent = Agent(model=LiteLlm(model="vertex_ai/meta/llama-4-scout-17b-16e-instruct-maas"), ...)
```

### Claude on Vertex AI (direct)
```python
# Python: register Claude class with ADK registry
from google.adk.models import Claude
# Then use via Vertex AI backend
```

### Fine-tuned models on Vertex AI
```python
agent = Agent(model="projects/PROJECT_ID/locations/LOCATION/endpoints/ENDPOINT_ID", ...)
```

### Vertex AI setup
```bash
# .env
GOOGLE_GENAI_USE_VERTEXAI=TRUE
GOOGLE_CLOUD_PROJECT=your_project
GOOGLE_CLOUD_LOCATION=us-central1

# Auth
gcloud auth application-default login
```

---

## Deployment

| Option | Description | Best For |
|--------|-------------|----------|
| **Agent Engine (Vertex AI)** | Fully managed, auto-scaling | Production, lowest ops |
| **Cloud Run** | Serverless containers | Simple scaling, cost-efficient |
| **GKE** | Managed Kubernetes | Full control, open models |
| **Custom containers** | Docker/Podman anywhere | Offline, any infra |

### Local development
```bash
adk web                    # Browser dev UI
adk run my_agent           # Terminal
adk api_server             # FastAPI REST API
```

---

## Visual Builder

Experimental web UI for drag-and-drop agent creation (`adk web --port 8000`).

- Creates agents visually (LLM, Sequential, Parallel, Loop)
- Generates `.yaml` config files + Python tool code
- Supports prebuilt and custom tools
- Test agents interactively in the UI
- Available in ADK Python v1.18.0+

---

## Source Links

### Getting Started
- [About ADK](https://google.github.io/adk-docs/get-started/about/)
- [Quickstart](https://google.github.io/adk-docs/get-started/quickstart/)

### Tutorials
- [Agent Team Tutorial (multi-step)](https://google.github.io/adk-docs/tutorials/agent-team/)

### Agents
- [Agents Overview](https://google.github.io/adk-docs/agents/)
- [LLM Agents](https://google.github.io/adk-docs/agents/llm-agents/)
- [Workflow Agents](https://google.github.io/adk-docs/agents/workflow-agents/)
- [Sequential Agents](https://google.github.io/adk-docs/agents/workflow-agents/sequential-agents/)
- [Parallel Agents](https://google.github.io/adk-docs/agents/workflow-agents/parallel-agents/)
- [Loop Agents](https://google.github.io/adk-docs/agents/workflow-agents/loop-agents/)
- [Custom Agents](https://google.github.io/adk-docs/agents/custom-agents/)
- [Multi-Agent Systems](https://google.github.io/adk-docs/agents/multi-agents/)

### Tools
- [Custom Tools](https://google.github.io/adk-docs/tools-custom/)
- [MCP Tools](https://google.github.io/adk-docs/tools-custom/mcp-tools/)
- [Integrations Catalog](https://google.github.io/adk-docs/integrations/)
- [Skills](https://google.github.io/adk-docs/skills/)

### Sessions, State & Memory
- [Sessions Overview](https://google.github.io/adk-docs/sessions/)
- [Session Management](https://google.github.io/adk-docs/sessions/session/)
- [State Management](https://google.github.io/adk-docs/sessions/state/)
- [Memory (Cross-Session)](https://google.github.io/adk-docs/sessions/memory/)

### Callbacks
- [Callbacks Overview](https://google.github.io/adk-docs/callbacks/)
- [Types of Callbacks](https://google.github.io/adk-docs/callbacks/types-of-callbacks/)

### Models & Vertex AI
- [Vertex AI / Open Models](https://google.github.io/adk-docs/agents/models/vertex/)

### Deployment & Tooling
- [Deployment Options](https://google.github.io/adk-docs/deploy/)
- [Visual Builder](https://google.github.io/adk-docs/visual-builder/)
- [Runtime](https://google.github.io/adk-docs/runtime/)

---

## Key Gotchas & Tips

1. **Each agent can only have ONE parent.** Reusing an agent instance in two `sub_agents` lists raises `ValueError`.
2. **`output_key` is your friend.** It auto-saves agent responses to state — essential for pipeline data flow.
3. **Tool docstrings matter enormously.** The LLM reads them to decide when to call tools. Bad docstring = tool never gets called.
4. **Don't modify session.state directly.** Always go through `output_key`, `EventActions`, or `ToolContext.state`.
5. **`temp:` state is per-invocation only.** Use it for intermediate calculations, not cross-turn data.
6. **ParallelAgent children should write to distinct state keys** to avoid race conditions.
7. **`description` is for OTHER agents, `instruction` is for THIS agent.** Descriptions are read by parent LLMs for routing decisions.
8. **MCP connections are stateful.** Unlike REST, they maintain persistent connections — impacts scaling.
9. **`adk web` handles MCP async automatically**, but production deployments need synchronous agent definition.
10. **Gemini Live API tool limits**: 128 functions (Vertex AI) / 512 (AI Studio). Recommended 10-20 for quality. There is NO 5-tool limit — that was a misconception. Live API supports function calling + Google Search but NOT code execution, Google Maps, or URL context.
