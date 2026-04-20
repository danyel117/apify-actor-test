"""Main entry point for the X Colombia candidate monitoring Actor."""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from apify import Actor, Event
from apify_client import ApifyClientAsync


PAYLOAD_KEY = 'latest-posts.json'
SUMMARY_KEY = 'summary.json'
DEFAULT_MAX_POSTS_PER_CANDIDATE = 10
SOURCE_ACTOR_ID = 'xquik/x-tweet-scraper'
DEFAULT_CANDIDATES = [
    {'name': 'Iván Cepeda', 'query': '("Iván Cepeda" OR "Ivan Cepeda")'},
    {'name': 'Paloma Valencia', 'query': '"Paloma Valencia"'},
    {'name': 'Abelardo De La Espriella', 'query': '("Abelardo De La Espriella" OR "Abelardo de la Espriella")'},
]


@dataclass(slots=True)
class CandidateQuery:
    name: str
    query: str


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def get_source_apify_token() -> str:
    token = os.getenv('SOURCE_APIFY_TOKEN') or os.getenv('APIFY_TOKEN')
    if not token:
        raise ValueError(
            'This Actor needs an Apify token to call the source X scraper actor. '
            'Set SOURCE_APIFY_TOKEN as a secret env var, or provide APIFY_TOKEN locally.'
        )
    return token


def validate_input(actor_input: dict) -> tuple[list[CandidateQuery], int]:
    raw_candidates = actor_input.get('candidates') or DEFAULT_CANDIDATES
    if not isinstance(raw_candidates, list):
        msg = 'Input field `candidates` must be an array of objects with `name` and `query`.'
        raise ValueError(msg)

    candidates: list[CandidateQuery] = []
    for index, candidate in enumerate(raw_candidates, start=1):
        if not isinstance(candidate, dict):
            msg = f'Candidate #{index} must be an object with `name` and `query`.'
            raise ValueError(msg)

        name = str(candidate.get('name', '')).strip()
        query = str(candidate.get('query', '')).strip()
        if not name or not query:
            msg = f'Candidate #{index} must define non-empty `name` and `query` values.'
            raise ValueError(msg)
        candidates.append(CandidateQuery(name=name, query=query))

    max_posts = int(actor_input.get('max_posts_per_candidate') or DEFAULT_MAX_POSTS_PER_CANDIDATE)
    if max_posts < 1:
        raise ValueError('`max_posts_per_candidate` must be at least 1.')

    return candidates, max_posts


def build_source_input(candidate: CandidateQuery, max_posts: int) -> dict[str, Any]:
    return {
        'searchTerms': [candidate.query],
        'queryType': 'Latest',
        'maxItems': max_posts,
        'includeSearchTerms': True,
    }


def extract_items(list_result: Any) -> list[dict[str, Any]]:
    items = getattr(list_result, 'items', None)
    if items is not None:
        return list(items)
    if isinstance(list_result, dict):
        return list(list_result.get('items', []))
    return []


def map_post(candidate: CandidateQuery, raw_post: dict[str, Any]) -> dict[str, Any]:
    author = raw_post.get('author') or {}
    author_username = author.get('username') or author.get('userName')
    return {
        'candidate_name': candidate.name,
        'search_query': candidate.query,
        'post_id': raw_post.get('id'),
        'post_url': raw_post.get('url') or raw_post.get('twitterUrl'),
        'author_display_name': author.get('name'),
        'author_handle': f"@{author_username}" if author_username else None,
        'author_profile_url': author.get('url') or author.get('twitterUrl'),
        'posted_at': raw_post.get('createdAt'),
        'text': raw_post.get('text'),
        'lang': raw_post.get('lang'),
        'reply_count': raw_post.get('replyCount'),
        'repost_count': raw_post.get('retweetCount'),
        'like_count': raw_post.get('likeCount'),
        'bookmark_count': raw_post.get('bookmarkCount'),
        'view_count': raw_post.get('viewCount'),
        'is_reply': raw_post.get('isReply'),
        'is_retweet': raw_post.get('isRetweet'),
        'is_quote': raw_post.get('isQuote'),
        'scraped_at': utc_now_iso(),
        'source_actor': SOURCE_ACTOR_ID,
    }


async def fetch_candidate_posts(
    client: ApifyClientAsync,
    candidate: CandidateQuery,
    max_posts: int,
) -> list[dict[str, Any]]:
    source_input = build_source_input(candidate, max_posts)
    Actor.log.info(f'Running source actor for {candidate.name} with query: {candidate.query}')
    run = await client.actor(SOURCE_ACTOR_ID).call(run_input=source_input)
    dataset_id = run.get('defaultDatasetId')
    if not dataset_id:
        return []

    list_result = await client.dataset(dataset_id).list_items(limit=max_posts)
    raw_items = extract_items(list_result)
    return [map_post(candidate, item) for item in raw_items[:max_posts]]


def build_payload(candidate_results: list[dict[str, Any]], max_posts: int) -> dict[str, Any]:
    total_posts = sum(candidate['post_count'] for candidate in candidate_results)
    return {
        'source': 'x.com',
        'source_actor': SOURCE_ACTOR_ID,
        'scraped_at': utc_now_iso(),
        'max_posts_per_candidate': max_posts,
        'candidate_count': len(candidate_results),
        'total_posts': total_posts,
        'candidates': candidate_results,
    }


def build_summary(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        'source': payload['source'],
        'source_actor': payload['source_actor'],
        'scraped_at': payload['scraped_at'],
        'max_posts_per_candidate': payload['max_posts_per_candidate'],
        'candidate_count': payload['candidate_count'],
        'total_posts': payload['total_posts'],
        'candidates': [
            {
                'name': candidate['name'],
                'query': candidate['query'],
                'status': candidate['status'],
                'post_count': candidate['post_count'],
            }
            for candidate in payload['candidates']
        ],
    }


async def main() -> None:
    """Run the Actor and output one JSON payload for n8n."""
    async with Actor:
        async def on_aborting() -> None:
            await asyncio.sleep(1)
            await Actor.exit()

        Actor.on(Event.ABORTING, on_aborting)

        actor_input = await Actor.get_input() or {}
        candidates, max_posts = validate_input(actor_input)

        apify_token = get_source_apify_token()
        client = ApifyClientAsync(token=apify_token)
        candidate_results: list[dict[str, Any]] = []

        for candidate in candidates:
            try:
                posts = await fetch_candidate_posts(client, candidate, max_posts)
                Actor.log.info(f'Collected {len(posts)} posts for {candidate.name}.')
                candidate_results.append(
                    {
                        'name': candidate.name,
                        'query': candidate.query,
                        'status': 'ok',
                        'post_count': len(posts),
                        'posts': posts,
                    }
                )
            except Exception as exc:
                Actor.log.exception(exc)
                Actor.log.error(f'Failed to fetch posts for {candidate.name}.')
                candidate_results.append(
                    {
                        'name': candidate.name,
                        'query': candidate.query,
                        'status': 'error',
                        'error': str(exc),
                        'post_count': 0,
                        'posts': [],
                    }
                )

        payload = build_payload(candidate_results, max_posts)
        summary = build_summary(payload)

        await Actor.push_data(payload)
        await Actor.set_value(PAYLOAD_KEY, payload)
        await Actor.set_value(SUMMARY_KEY, summary)
        Actor.log.info(f'Payload saved to key-value store as {PAYLOAD_KEY}')
