from __future__ import annotations

import argparse
from datetime import datetime
import logging

import requests

from app.config import load_settings
from app.db import get_session
from app.logging_utils import configure_logging
from app.repository import fetch_unsent_scored_articles, get_topic, mark_articles_sent

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 2000


def format_article_block(article, timezone) -> str:
    published = article.published_at.astimezone(timezone).strftime("%Y-%m-%d") if article.published_at else "Unknown"
    categories = ", ".join(article.categories or [])
    snippet = article.snippet or ""
    block = (
        f"{article.title or 'Untitled'} | {published}\n"
        f"{snippet}\n"
        f"Score: {article.score}\n"
        f"Categories: {categories}\n"
        f"{article.link}"
    )
    return block.strip()


def truncate_block(block: str, limit: int) -> str:
    if len(block) <= limit:
        return block
    lines = block.split("\n")
    if len(lines) < 5:
        return block[: limit - 1] + "…"
    title_line = lines[0]
    score_line = lines[2]
    categories_line = lines[3]
    link_line = lines[4]
    base = "\n".join([title_line, "", score_line, categories_line, link_line])
    available = limit - len(base) - 1
    if available <= 0:
        return base[: limit - 1] + "…"
    snippet = lines[1]
    truncated_snippet = snippet[: max(0, available - 1)] + "…"
    return "\n".join([title_line, truncated_snippet, score_line, categories_line, link_line])


def chunk_blocks(blocks: list[str], limit: int = MAX_MESSAGE_LENGTH) -> list[str]:
    messages: list[str] = []
    current = ""
    for block in blocks:
        block = truncate_block(block, limit)
        if not current:
            current = block
            continue
        if len(current) + 2 + len(block) <= limit:
            current = f"{current}\n\n{block}"
        else:
            messages.append(current)
            current = block
    if current:
        messages.append(current)
    return messages


def send_discord_messages(webhook_url: str, messages: list[str]) -> None:
    for message in messages:
        payload = {"embeds": [{"description": message}]}
        response = requests.post(webhook_url, json=payload, timeout=30)
        response.raise_for_status()


def send_for_topic(topic_id: int) -> None:
    settings = load_settings()
    configure_logging(settings.log_level)

    with get_session() as session:
        topic = get_topic(session, topic_id)
        if not topic:
            logger.info("topic_not_found", extra={"topic_id": topic_id})
            return
        if not topic.is_enabled:
            logger.info("topic_disabled", extra={"topic_id": topic_id})
            return

        articles = fetch_unsent_scored_articles(session, topic_id, topic.score_threshold)
        if not articles:
            logger.info("no_articles_to_send", extra={"topic_id": topic_id})
            return

        blocks = [format_article_block(article, settings.default_timezone) for article in articles]
        messages = chunk_blocks(blocks, MAX_MESSAGE_LENGTH)
        send_discord_messages(topic.discord_webhook_url, messages)

        mark_articles_sent(session, [article.id for article in articles])
        logger.info("articles_sent", extra={"topic_id": topic_id, "count": len(articles)})


def main() -> None:
    parser = argparse.ArgumentParser(description="Send scored articles to Discord")
    parser.add_argument("--topic-id", type=int, required=True)
    args = parser.parse_args()
    send_for_topic(args.topic_id)


if __name__ == "__main__":
    main()
