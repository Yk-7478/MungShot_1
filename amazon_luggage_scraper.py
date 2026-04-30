"""
Amazon India luggage search scraper using Playwright.

This script:
1) Accepts an Amazon India search URL.
2) Scrapes product cards for:
   - Product Title
   - Price
   - Original List Price
   - Discount Percentage
   - Star Rating
   - Number of Reviews
3) Adds basic anti-blocking techniques:
   - Random user-agent rotation (per run)
   - Random delay between actions/pages
4) Saves results as a structured JSON array.

Usage examples:
    python amazon_luggage_scraper.py "https://www.amazon.in/s?k=luggage+brands+safari+skybags+american+tourister"
    python amazon_luggage_scraper.py "<URL>" --pages 3 --min-delay 1.5 --max-delay 4.0 --output results.json
"""

import argparse
import json
import os
import random
import re
import time
from typing import Dict, List, Optional
from urllib.parse import urljoin

import google.generativeai as genai
from playwright.sync_api import sync_playwright


# A small set of realistic desktop user agents for rotation.
# We choose one randomly for the whole browser context in each run.
USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) "
        "Gecko/20100101 Firefox/124.0"
    ),
]

# Required system prompt provided by user for business analysis.
ANALYSIS_SYSTEM_PROMPT = (
    "You are an expert retail analyst. Analyze this luggage pricing and review data. "
    "Return exactly 5 non-obvious business insights about which brand is winning, "
    "value-for-money trends, or pricing strategies."
)


def random_sleep(min_delay: float, max_delay: float) -> None:
    """Sleep for a random duration between min_delay and max_delay seconds."""
    delay = random.uniform(min_delay, max_delay)
    time.sleep(delay)


def clean_text(value: Optional[str]) -> Optional[str]:
    """Normalize whitespace and return None for empty values."""
    if value is None:
        return None
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned if cleaned else None


def extract_number(value: Optional[str]) -> Optional[float]:
    """
    Extract a numeric value from text.
    Example: '4.3 out of 5 stars' -> 4.3
    """
    if not value:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)", value.replace(",", ""))
    return float(match.group(1)) if match else None


def extract_int(value: Optional[str]) -> Optional[int]:
    """
    Extract integer from text.
    Example: '1,234 ratings' -> 1234
    """
    if not value:
        return None
    match = re.search(r"(\d[\d,]*)", value)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def extract_discount_percentage(value: Optional[str]) -> Optional[int]:
    """
    Extract discount percentage.
    Example: '32% off' -> 32
    """
    if not value:
        return None
    match = re.search(r"(\d+)\s*%", value)
    return int(match.group(1)) if match else None


def _clean_insights(raw_text: str) -> List[str]:
    """
    Convert LLM output into a clean list of exactly 5 strings.

    This function accepts either:
    - JSON list output, or
    - Plain text with numbering/bullets/new lines
    """
    text = raw_text.strip()
    insights: List[str] = []

    # Try JSON first because it is easiest to parse reliably.
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, str):
                    cleaned = clean_text(item)
                    if cleaned:
                        insights.append(cleaned)
    except json.JSONDecodeError:
        pass

    # Fallback: parse plain-text lines/bullets.
    if not insights:
        lines = [clean_text(line) for line in text.splitlines()]
        for line in lines:
            if not line:
                continue
            # Remove common bullet/number prefixes like:
            # "1. ", "2) ", "- ", "* ", "• "
            cleaned = re.sub(r"^\s*(?:\d+[\.\)]\s*|[-*•]\s*)", "", line).strip()
            if cleaned:
                insights.append(cleaned)

    # Enforce exactly 5 entries.
    insights = insights[:5]
    while len(insights) < 5:
        insights.append("No additional insight generated.")

    return insights


def analyze_luggage_data_with_llm(
    json_data_str: str,
    provider: str = "google",
    model: Optional[str] = None,
) -> List[str]:
    """
    Send scraped luggage JSON data to an LLM and return exactly 5 clean insight strings.

    Args:
        json_data_str: Scraped product data encoded as a JSON string.
        provider: "openai" or "google" (for google-generativeai / Gemini).
        model: Optional model override.
               Defaults:
               - google -> "gemini-1.5-flash"
               - openai -> "gpt-4.1-mini"

    Returns:
        List[str]: Exactly 5 insights.
    """
    provider_normalized = provider.strip().lower()
    user_prompt = (
        "Here is the luggage dataset in JSON string format:\n\n"
        f"{json_data_str}\n\n"
        "Return ONLY the 5 insights as a JSON array of strings."
    )

    if provider_normalized == "openai":
        from openai import OpenAI

        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        chosen_model = model or "gpt-4.1-mini"
        response = client.responses.create(
            model=chosen_model,
            input=[
                {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        raw_output = response.output_text
        return _clean_insights(raw_output)

    if provider_normalized in {"google", "gemini", "google-generativeai"}:
        # Support either GEMINI_API_KEY or GOOGLE_API_KEY for convenience.
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("Set GEMINI_API_KEY (or GOOGLE_API_KEY) before calling Gemini analysis.")
        genai.configure(api_key=api_key)
        chosen_model = model or "gemini-1.5-flash"
        gemini_model = genai.GenerativeModel(chosen_model)
        response = gemini_model.generate_content(
            [
                ANALYSIS_SYSTEM_PROMPT,
                user_prompt,
            ],
            generation_config={"temperature": 0.2},
        )
        raw_output = response.text or ""
        return _clean_insights(raw_output)

    raise ValueError("provider must be 'openai' or 'google'")


def parse_product_card(card) -> Optional[Dict]:
    """
    Parse one Amazon product card node into a dictionary.
    Returns None if title is missing (usually non-product widgets/ads).
    """
    # Product title
    title = clean_text(card.locator("h2 span").first.text_content())
    if not title:
        return None

    # Product URL (relative link to absolute URL)
    href = card.locator("h2 a").first.get_attribute("href")
    product_url = urljoin("https://www.amazon.in", href) if href else None

    # Current price (whole + fractional parts are often split)
    price_whole = clean_text(card.locator("span.a-price-whole").first.text_content())
    price_fraction = clean_text(card.locator("span.a-price-fraction").first.text_content())
    price = None
    if price_whole:
        normalized_whole = price_whole.replace(",", "").replace(".", "")
        price_string = f"{normalized_whole}.{price_fraction}" if price_fraction else normalized_whole
        try:
            price = float(price_string)
        except ValueError:
            price = None

    # Original list price / MRP
    original_price_text = clean_text(
        card.locator("span.a-price.a-text-price span.a-offscreen").first.text_content()
    )
    original_list_price = None
    if original_price_text:
        original_number = re.sub(r"[^\d.]", "", original_price_text.replace(",", ""))
        try:
            original_list_price = float(original_number) if original_number else None
        except ValueError:
            original_list_price = None

    # Discount percentage
    discount_text = clean_text(card.locator("span.a-letter-space + span").first.text_content())
    # Fallback selector often containing "XX% off"
    if not discount_text:
        discount_text = clean_text(card.locator("span.a-size-base.a-color-price").first.text_content())
    discount_percentage = extract_discount_percentage(discount_text)

    # Star rating
    rating_text = clean_text(card.locator("span.a-icon-alt").first.text_content())
    star_rating = extract_number(rating_text)

    # Number of reviews/ratings
    reviews_text = clean_text(card.locator("span.a-size-base.s-underline-text").first.text_content())
    if not reviews_text:
        reviews_text = clean_text(
            card.locator("a[href*='customerReviews'] span.a-size-base").first.text_content()
        )
    number_of_reviews = extract_int(reviews_text)

    return {
        "product_title": title,
        "price": price,
        "original_list_price": original_list_price,
        "discount_percentage": discount_percentage,
        "star_rating": star_rating,
        "number_of_reviews": number_of_reviews,
        "product_url": product_url,
    }


def scrape_amazon_search(
    search_url: str,
    pages: int,
    min_delay: float,
    max_delay: float,
) -> List[Dict]:
    """
    Scrape Amazon search result pages and return product data list.
    """
    results: List[Dict] = []
    seen_urls = set()

    with sync_playwright() as p:
        # Rotate UA each run to vary browser fingerprint slightly.
        user_agent = random.choice(USER_AGENTS)
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=user_agent,
            viewport={"width": random.choice([1366, 1440, 1536]), "height": random.choice([768, 900, 864])},
            locale="en-IN",
        )
        page = context.new_page()

        current_url = search_url
        for page_number in range(1, pages + 1):
            print(f"[INFO] Scraping page {page_number}: {current_url}")
            page.goto(current_url, wait_until="domcontentloaded", timeout=60000)

            # Random delay after page load to mimic human browsing rhythm.
            random_sleep(min_delay, max_delay)

            # Wait for main search results container.
            page.wait_for_selector("div.s-main-slot", timeout=30000)

            # Gather product cards from search results.
            cards = page.locator("div.s-main-slot div[data-component-type='s-search-result']")
            count = cards.count()
            print(f"[INFO] Found {count} result cards on page {page_number}")

            for i in range(count):
                card = cards.nth(i)
                try:
                    item = parse_product_card(card)
                    if not item:
                        continue

                    # Avoid duplicates by product URL when available.
                    product_url = item.get("product_url")
                    dedupe_key = product_url or item["product_title"]
                    if dedupe_key in seen_urls:
                        continue
                    seen_urls.add(dedupe_key)

                    results.append(item)
                except Exception as exc:
                    # Keep scraper resilient if one card structure breaks.
                    print(f"[WARN] Could not parse a card on page {page_number}: {exc}")

            # Move to next page when possible.
            next_button = page.locator("a.s-pagination-next").first
            if page_number < pages and next_button.count() > 0:
                next_href = next_button.get_attribute("href")
                if not next_href:
                    break
                current_url = urljoin("https://www.amazon.in", next_href)

                # Random delay before navigating to next page.
                random_sleep(min_delay, max_delay)
            else:
                break

        context.close()
        browser.close()

    return results


def main() -> None:
    """Parse arguments, run scraper, and write JSON output."""
    parser = argparse.ArgumentParser(
        description="Scrape Amazon India search results for luggage products."
    )
    parser.add_argument(
        "search_url",
        help="Amazon India search URL (e.g., https://www.amazon.in/s?k=luggage+brands+safari)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=2,
        help="Number of pages to scrape (default: 2)",
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=1.5,
        help="Minimum random delay in seconds (default: 1.5)",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=4.0,
        help="Maximum random delay in seconds (default: 4.0)",
    )
    parser.add_argument(
        "--output",
        default="amazon_luggage_data.json",
        help="Output JSON file path (default: amazon_luggage_data.json)",
    )
    args = parser.parse_args()

    if args.pages < 1:
        raise ValueError("--pages must be at least 1")
    if args.min_delay < 0 or args.max_delay < 0:
        raise ValueError("Delays must be non-negative")
    if args.min_delay > args.max_delay:
        raise ValueError("--min-delay cannot be greater than --max-delay")

    data = scrape_amazon_search(
        search_url=args.search_url,
        pages=args.pages,
        min_delay=args.min_delay,
        max_delay=args.max_delay,
    )

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"[INFO] Scraping complete. {len(data)} unique products saved to {args.output}")


if __name__ == "__main__":
    main()
