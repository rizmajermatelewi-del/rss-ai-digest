# RSS / Google Alerts → AI daily digest

Stop reading 200 alerts a day. This script pulls every RSS feed you follow (including Google Alerts), has Claude summarise, categorise and score each new item for relevance to *your* topic, and hands you a ranked CSV plus a one-page HTML digest.

**Built for:** founders, analysts and marketing teams tracking competitors, a market, or news about their brand.

## What it does
1. Reads every feed in `feeds.txt` (Google Alerts → *Deliver to: RSS feed*)
2. Skips items it has already processed (`seen.json`)
3. Sends new items to Claude in batches of 20 (fewer API calls, lower cost)
4. Gets back structured data per item: one-line summary, category, relevance 1–5, sentiment
5. Writes `output/digest.csv` (for Sheets/Excel) and `output/digest.html` (readable, sorted by relevance)

Run it daily with Windows Task Scheduler or cron and the digest is waiting every morning.

## Run it
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...        # Windows: set ANTHROPIC_API_KEY=...
python digest.py --topic "AI tools for small businesses"
```

## Design choices
- **Structured outputs** (Pydantic schema), so every row has the same fields and nothing needs regex parsing
- **Batching**: 20 items per request instead of 20 requests
- **Defensive**: item IDs the model didn't receive are dropped, never written to the file
- **Tested**: `python test_digest.py` runs offline with a stub client

Stack: Python, Claude API, feedparser, Pydantic.
