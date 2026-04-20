## What does X Colombia Candidate Monitor do?

**X Colombia Candidate Monitor** collects the **latest 10 posts** for **Iván Cepeda**, **Paloma Valencia**, and **Abelardo De La Espriella**, and outputs everything as **one JSON payload**. Instead of scraping X directly in this Actor, it orchestrates a dedicated Apify X scraper actor under the hood and reshapes the result into a stable payload stored in the Apify dataset and in the default key-value store as `latest-posts.json`.

You can run it locally with `apify run` or on the [Apify platform](https://apify.com/) for monitoring, scheduling, storage, and API access. The intended downstream use is to trigger an n8n workflow, fetch the JSON payload, and pass those posts into an AI step for sentiment analysis.

## Why use X Colombia Candidate Monitor?

This Actor is useful if you want a simple political monitoring feed without building a full crawler or database layer.

Common use cases:

- Get the most recent public X conversation around each candidate.
- Feed one clean JSON object directly into n8n.
- Run downstream AI analysis on the latest candidate mentions.
- Schedule recurring political sentiment checks in Apify.

The Actor is intentionally shaped for automation: one run produces one payload.

## How to use X Colombia Candidate Monitor

1. Open the Actor in Apify Console or run it locally with `apify run`.
2. In the **Input** tab, keep the default candidate list or replace it with your own search queries.
3. Leave `max_posts_per_candidate` at `10` if you want the standard sentiment-analysis payload.
4. Run the Actor.
5. Read the payload from the dataset or from `latest-posts.json` in the key-value store.
6. In n8n, trigger on Actor completion and fetch `latest-posts.json` for the next AI step.

## Input

Configure the Actor from the **Input** tab.

Main fields:

- `candidates`: JSON array of candidate definitions with `name` and `query`.
- `max_posts_per_candidate`: Maximum number of recent posts returned for each candidate. Default: `10`.

Example input:

```json
{
  "candidates": [
    {
      "name": "Iván Cepeda",
      "query": "(\"Iván Cepeda\" OR \"Ivan Cepeda\")"
    },
    {
      "name": "Paloma Valencia",
      "query": "\"Paloma Valencia\""
    },
    {
      "name": "Abelardo De La Espriella",
      "query": "(\"Abelardo De La Espriella\" OR \"Abelardo de la Espriella\")"
    }
  ],
  "max_posts_per_candidate": 10
}
```

## Output

The Actor produces a single JSON payload per run.

It is available in two places:

- Dataset: one item containing the full payload.
- Key-value store: `latest-posts.json`.

Example output:

```json
{
  "source": "x.com",
  "scraped_at": "2026-04-20T17:00:00.000000+00:00",
  "max_posts_per_candidate": 10,
  "candidate_count": 3,
  "total_posts": 30,
  "candidates": [
    {
      "name": "Iván Cepeda",
      "query": "(\"Iván Cepeda\" OR \"Ivan Cepeda\")",
      "status": "ok",
      "post_count": 10,
      "posts": [
        {
          "post_id": "1901234567890123456",
          "post_url": "https://x.com/example/status/1901234567890123456",
          "author_display_name": "Example User",
          "author_handle": "@example",
          "posted_at": "2026-04-20T16:55:00.000Z",
          "text": "Post mentioning Iván Cepeda...",
          "lang": "es"
        }
      ]
    }
  ]
}
```

You can download the dataset in various formats such as JSON, HTML, CSV, or Excel.

## Data table

| Field | Description |
| --- | --- |
| `source` | Source platform, currently `x.com` |
| `source_actor` | Apify Store actor used to fetch the X data |
| `scraped_at` | UTC timestamp for the run payload |
| `max_posts_per_candidate` | Post limit used for each candidate |
| `candidate_count` | Number of candidate buckets in the payload |
| `total_posts` | Total posts included across all candidates |
| `candidates` | Array of candidate result objects |
| `candidates[].name` | Candidate label |
| `candidates[].query` | Search query used on X |
| `candidates[].status` | Scraping status for that candidate |
| `candidates[].post_count` | Number of posts returned for that candidate |
| `candidates[].posts` | Array of post objects for downstream AI or automation |

## Pricing / Cost estimation

How much does it cost to scrape the latest candidate mentions?

This Actor only opens a few X search pages and scrolls a limited number of times, so it should stay relatively light for small monitoring runs. Cost mainly depends on how often you schedule it and whether X is slow or harder to load on a given run.

For the default setup with three candidates and 10 posts each, the run should remain small enough for testing and automation.

## Tips or Advanced options

- Keep `max_posts_per_candidate` at `10` if the payload feeds an AI prompt.
- Add spelling variants or aliases to queries when you need broader coverage.
- If X returns too few posts, increase `max_scrolls` slightly.
- Use the key-value store payload in n8n when you want one clean JSON object instead of many dataset rows.

## FAQ, disclaimers, and support

This Actor depends on a dedicated Apify Store X scraper actor because direct public X search pages are heavily restricted for logged-out traffic. If you run this locally, you need an `APIFY_TOKEN`; on the Apify platform that token is provided automatically.

Use the Actor in compliance with X terms, local law, and your internal data policies. If you later want account-level enrichment, topic clustering, or automatic sentiment scoring in the Actor itself, those can be added as follow-up improvements.
