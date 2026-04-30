# Amazon India Luggage Scraper (Playwright)

## 1) Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 2) Install Python dependencies

```bash
pip install -r requirements.txt
```

If you also want AI analysis of scraped JSON (Gemini), set:

```bash
export GEMINI_API_KEY="your_gemini_key"
# optional alias supported by the script:
# export GOOGLE_API_KEY="your_gemini_key"
```

## 3) Install Playwright browser binaries

```bash
python -m playwright install chromium
```

## 4) Run the scraper

```bash
python amazon_luggage_scraper.py "https://www.amazon.in/s?k=luggage+brands+safari+skybags+american+tourister"
```

Optional arguments:

```bash
python amazon_luggage_scraper.py "<SEARCH_URL>" --pages 3 --min-delay 1.5 --max-delay 4.0 --output luggage_results.json
```

## Output

The script writes a JSON array to the output file (default: `amazon_luggage_data.json`), where each element contains:

- `product_title`
- `price`
- `original_list_price`
- `discount_percentage`
- `star_rating`
- `number_of_reviews`
- `product_url`

## Run as FastAPI backend

Start API server:

```bash
uvicorn main:app --reload --port 8000
```

Endpoints:

- `GET /api/scrape?brand=Safari`
- `POST /api/insights`

Example `POST /api/insights` body:

```json
{
  "data": [
    {
      "product_title": "Safari Trolley Bag",
      "price": 2499.0,
      "original_list_price": 4999.0,
      "discount_percentage": 50,
      "star_rating": 4.1,
      "number_of_reviews": 1234,
      "product_url": "https://www.amazon.in/..."
    }
  ],
  "provider": "google"
}
```

## Notes

- Amazon may change HTML structure frequently; selectors may need periodic updates.
- Respect website terms of service and legal requirements before scraping at scale.
- Random delay and user-agent rotation are included, but do not guarantee bypassing anti-bot systems.
