"""
GeminiShop Cloud Service - ADK Research Backend
Deployed on Google Cloud Run for the Gemini Live Agent Challenge
"""
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google import genai
from google.genai import types

# Import the research agent
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from agents import root_agent

app = FastAPI(
    title="GeminiShop Research Service",
    description="ADK-powered product research backend for GeminiShop",
    version="1.0.0"
)

# CORS for desktop app to call this service
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize ADK Runner
session_service = InMemorySessionService()
runner = Runner(
    agent=root_agent,
    app_name="geminishop_research",
    session_service=session_service,
)


class ResearchRequest(BaseModel):
    query: str
    product_name: str = ""
    max_price: str = ""


class AlternativesRequest(BaseModel):
    product_name: str
    category: str = ""
    budget: str = ""


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "GeminiShop Research Service",
        "status": "running",
        "version": "1.0.0",
        "agent": root_agent.name if hasattr(root_agent, 'name') else "research_agent",
    }


@app.get("/health")
async def health():
    """Detailed health check"""
    return {
        "status": "healthy",
        "agent_loaded": root_agent is not None,
        "api_key_present": bool(os.environ.get("GOOGLE_API_KEY")),
    }


@app.post("/research")
async def research_product(request: ResearchRequest):
    """
    Research a product across retailers using ADK agents.

    This endpoint uses Google ADK with google_search to find:
    - Prices across 10+ retailers
    - Active deals and coupons
    - Product reviews and ratings
    - Local/regional availability
    """
    try:
        # Create a new session for this research task
        session = await session_service.create_session(
            app_name="geminishop_research",
            user_id="cloud_user",
        )

        # Build the search query
        search_query = request.query
        if request.product_name:
            search_query = f"{request.product_name} {search_query}".strip()
        if request.max_price:
            search_query += f" under {request.max_price}"

        # Package the query as a user message
        user_content = types.Content(
            role="user",
            parts=[types.Part(text=search_query)]
        )

        # Run the agent pipeline
        final_response = None
        async for event in runner.run_async(
            user_id="cloud_user",
            session_id=session.id,
            new_message=user_content,
        ):
            if event.is_final_response():
                # Get the final text response
                if event.content and event.content.parts:
                    final_response = event.content.parts[0].text

        if not final_response:
            raise HTTPException(status_code=500, detail="No response from agent")

        # Try to parse as JSON if possible
        import json
        try:
            parsed = json.loads(final_response)
            return {
                "status": "success",
                "query": search_query,
                "results": parsed,
                "raw_response": final_response,
            }
        except json.JSONDecodeError:
            # Return as text if not JSON
            return {
                "status": "success",
                "query": search_query,
                "results": {"response": final_response},
                "raw_response": final_response,
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Research failed: {str(e)}")


@app.post("/alternatives")
async def find_alternatives(request: AlternativesRequest):
    """
    Find alternative products similar to the given product.
    """
    try:
        session = await session_service.create_session(
            app_name="geminishop_research",
            user_id="cloud_user",
        )

        # Build search query for alternatives
        query = f"alternatives to {request.product_name}"
        if request.category:
            query += f" in {request.category} category"
        if request.budget:
            query += f" within budget {request.budget}"

        user_content = types.Content(
            role="user",
            parts=[types.Part(text=query)]
        )

        final_response = None
        async for event in runner.run_async(
            user_id="cloud_user",
            session_id=session.id,
            new_message=user_content,
        ):
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response = event.content.parts[0].text

        if not final_response:
            raise HTTPException(status_code=500, detail="No response from agent")

        import json
        try:
            parsed = json.loads(final_response)
            return {
                "status": "success",
                "query": query,
                "alternatives": parsed,
                "raw_response": final_response,
            }
        except json.JSONDecodeError:
            return {
                "status": "success",
                "query": query,
                "alternatives": {"response": final_response},
                "raw_response": final_response,
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alternatives search failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
