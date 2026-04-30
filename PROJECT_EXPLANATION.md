# Project Explanation — End-to-End Flow

This document explains what is happening in this project across backend, frontend, data flow, and insight generation.

---

## 1) High-level objective

The project is a **competitive intelligence dashboard** for Amazon India luggage brands.

It is built with:

- **Backend (Python + FastAPI + Playwright)** for scraping and AI insight generation.
- **Frontend (Next.js + React + Tailwind + shadcn/ui + Recharts)** for interactive analysis and visualization.

The UI currently runs in a **stable dataset mode** using local data from `b_vXRkRdpkZBO/lib/mock-data.ts`.

---

## 2) Repository structure

- `amazon_luggage_scraper.py`  
  Core scraping + LLM analysis utilities.

- `main.py`  
  FastAPI app exposing `/api/scrape` and `/api/insights`.

- `requirements.txt`  
  Python dependencies (`playwright`, `fastapi`, `uvicorn`, `google-generativeai`, etc.).

- `SETUP.md`  
  Backend setup and API usage notes.

- `README.md`  
  Practical run instructions for backend + frontend.

- `b_vXRkRdpkZBO/`  
  Next.js frontend app.

---

## 3) Backend behavior

### 3.1 Scraper (`amazon_luggage_scraper.py`)

The scraper:

1. Accepts an Amazon India search URL.
2. Uses Playwright Chromium to load search pages.
3. Extracts for each product card:
   - Product Title
   - Price
   - Original List Price
   - Discount %
   - Star Rating
   - Number of Reviews
4. Deduplicates products.
5. Returns/saves structured JSON array.

Anti-blocking basics included:

- User-agent rotation (random from a small list).
- Random delays between actions/pages.

### 3.2 AI analysis function

`analyze_luggage_data_with_llm(json_data_str, provider="google", model=None)`:

- Sends JSON data string to Gemini (default) or OpenAI.
- Uses analyst-style system prompt.
- Normalizes LLM output into a **clean list of exactly 5 strings**.

### 3.3 FastAPI service (`main.py`)

Endpoints:

- `GET /api/scrape?brand=X`  
  Builds Amazon search query from `brand`, runs scraper, returns JSON data.

- `POST /api/insights`  
  Accepts scraped JSON payload and returns 5 insights.

CORS allows:

- `http://localhost:3000`
- `http://127.0.0.1:3000`

---

## 4) Frontend behavior

### 4.1 Dashboard composition

Main page renders `CompetitiveDashboard`, which includes:

- `FilterSidebar` (left filters + actions)
- `DashboardOverview` (KPIs + pricing chart + Agent Insights)
- `BrandComparison` (charts + comparison table)
- `ProductDrilldown` (table/grid product exploration)

### 4.2 Current data source mode

Frontend currently uses:

- `products`
- `brandMetrics`
- `agentInsights`

from `b_vXRkRdpkZBO/lib/mock-data.ts`.

This was intentionally changed from live API mode to avoid runtime instability.

### 4.3 Filter-specific insight generation

A button in the left sidebar:

- **Generate Filter Insights**

When clicked:

1. Takes the currently filtered product subset.
2. Calculates segment metrics (price, reviews, discount, rating, premium share, sentiment share).
3. Produces **exactly 5 insights** about that filtered subset.
4. Replaces content in the Agent Insights panel.

This lets the user choose filters first, then receive focused analysis.

---

## 5) Data flow (current)

Current (dataset mode):

1. App loads static dataset in memory.
2. User changes filters in sidebar.
3. `filteredProducts` and `filteredMetrics` recompute via `useMemo`.
4. User clicks **Generate Filter Insights**.
5. 5 tailored insights are generated and rendered in Agent Insights panel.

Optional (backend mode, available but not active by default):

1. Call `/api/scrape`.
2. Send response to `/api/insights`.
3. Render returned data + AI insights.

---

## 6) Styling system

Global styles are in `b_vXRkRdpkZBO/app/globals.css`.

It defines:

- Tailwind v4 imports and token mapping (`@theme inline`)
- Dark dashboard color tokens (`--background`, `--card`, `--border`, etc.)
- Chart color tokens for brands

Without these tokens, components render in plain black/white.

---

## 7) Runtime requirements and known constraints

### Node (frontend)

- Use **Node 22** for Next.js compatibility.
- Project includes:
  - `.node-version`
  - `.nvmrc`

### Python (backend)

- Use virtual environment `.venv`.
- Start backend with:
  - `python -m uvicorn main:app --reload --port 8000`

If uvicorn is run outside venv, `playwright` import can fail.

---

## 8) What is already completed

- Scraper implemented with required fields and JSON output.
- Gemini-based AI analysis function implemented (exactly 5 cleaned insights).
- FastAPI endpoints implemented (`/api/scrape`, `/api/insights`).
- Frontend dashboard integrated and stabilized in dataset mode.
- Filter-triggered 5-insight generation button added in left sidebar.
- Documentation added (`README.md`, `SETUP.md`, this file).

---

## 9) Suggested next improvements

- Add a UI toggle: **Dataset Mode / Live API Mode**.
- Move filter-insight generation to backend LLM (optional) for richer language.
- Add export options (CSV/JSON/PDF snapshot).
- Add caching for scrape/insight calls.
- Add test coverage for parser and insight-generation logic.

