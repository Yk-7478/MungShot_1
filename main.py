import json
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

from fastapi import FastAPI, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from amazon_luggage_scraper import analyze_luggage_data_with_llm, scrape_amazon_search


app = FastAPI(title="Luggage Intelligence API", version="1.0.0")

# Allow your Next.js frontend to call this backend locally.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class InsightsRequest(BaseModel):
    # Accepts the scraped JSON payload (array/object) directly.
    data: Any = Field(..., description="Scraped luggage JSON data")
    provider: str = Field(default="google", description="LLM provider: google or openai")
    model: Optional[str] = Field(default=None, description="Optional model override")


@app.get("/api/scrape")
async def scrape_brand(
    brand: str = Query(..., description="Brand query, e.g. Safari"),
    pages: int = Query(2, ge=1, le=10, description="Number of Amazon result pages to scrape"),
    min_delay: float = Query(1.5, ge=0.0, description="Minimum random delay in seconds"),
    max_delay: float = Query(4.0, ge=0.0, description="Maximum random delay in seconds"),
) -> Dict[str, Any]:
    """
    Trigger Playwright scraping for the requested brand.
    Example: GET /api/scrape?brand=Safari
    """
    if min_delay > max_delay:
        raise HTTPException(status_code=400, detail="min_delay cannot be greater than max_delay")

    search_url = f"https://www.amazon.in/s?k={quote_plus(f'{brand} luggage')}"

    try:
        data: List[Dict[str, Any]] = await run_in_threadpool(
            scrape_amazon_search,
            search_url,
            pages,
            min_delay,
            max_delay,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Scraping failed: {exc}") from exc

    return {
        "brand": brand,
        "search_url": search_url,
        "count": len(data),
        "data": data,
    }


@app.post("/api/insights")
async def get_insights(payload: InsightsRequest) -> Dict[str, Any]:
    """
    Accept scraped JSON data and return exactly 5 LLM-generated insights.
    """
    try:
        # Convert request data back to JSON string for the analysis helper.
        json_data_str = (
            payload.data
            if isinstance(payload.data, str)
            else json.dumps(payload.data, ensure_ascii=False)
        )
        insights = await run_in_threadpool(
            analyze_luggage_data_with_llm,
            json_data_str,
            payload.provider,
            payload.model,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Insight generation failed: {exc}") from exc

    return {"insights": insights}

