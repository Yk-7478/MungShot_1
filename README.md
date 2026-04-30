# MungShot 2 — Amazon India Luggage Intelligence

This project contains:

- **Python backend (FastAPI)**: Scrape Amazon India search listings with Playwright and generate AI insights (Gemini).
- **Next.js frontend dashboard** (`b_vXRkRdpkZBO`): Competitive intelligence UI with filters + “Generate Filter Insights”.

> Current default UI mode uses the **local dataset** in `b_vXRkRdpkZBO/lib/mock-data.ts` (stable).  
> The backend endpoints still exist if you want to switch to live scraping later.

---

## Backend (FastAPI) setup

From the repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
```

### Gemini API key

```bash
export GEMINI_API_KEY="YOUR_KEY"
# (optional alias)
# export GOOGLE_API_KEY="YOUR_KEY"
```

### Run backend

Always run via `python -m uvicorn` so it uses the venv packages:

```bash
source .venv/bin/activate
python -m uvicorn main:app --reload --port 8000
```

Check:

- `http://127.0.0.1:8000/docs`
- `GET http://127.0.0.1:8000/api/scrape?brand=Safari`

---

## Frontend (Next.js) setup

The frontend lives in `b_vXRkRdpkZBO/`.

### Node version

Use **Node 22** (Next can break on newer Node versions).  
This repo includes:

- `b_vXRkRdpkZBO/.node-version`
- `b_vXRkRdpkZBO/.nvmrc`

If you use `fnm`:

```bash
eval "$(fnm env)"
fnm use
node -v
```

### Install + run

```bash
cd b_vXRkRdpkZBO
npm install
npm run dev
```

Open:

- `http://localhost:3000`

---

## Using the Dashboard

### Filters

Use the left sidebar to filter by:

- Brands
- Price range
- Minimum rating
- Sentiment
- Category

### Generate Filter Insights (5 responses)

After setting filters, click:

**Generate Filter Insights**

This updates the “Agent Insights” panel with **exactly 5 filter-specific insights** derived from the currently filtered dataset.

---

## API Endpoints (optional)

If you want to use the backend endpoints:

- **Scrape**: `GET /api/scrape?brand=Safari`
- **Insights**: `POST /api/insights`

CORS is configured to allow `http://localhost:3000`.

---

## Troubleshooting

- **Frontend crashes / weird Next errors**: ensure you are on **Node 22**, then reinstall:

```bash
cd b_vXRkRdpkZBO
rm -rf node_modules .next
npm install
npm run dev
```

- **Backend `playwright` not found**: you started uvicorn outside the venv. Run:

```bash
source .venv/bin/activate
python -m uvicorn main:app --reload --port 8000
```

