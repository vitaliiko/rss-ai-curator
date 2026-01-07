from __future__ import annotations

import argparse
from datetime import datetime
from decimal import Decimal
import logging

import feedparser

from app.config import load_settings
from app.db import get_session
from app.llm import ScoreRequest, build_llm, score_articles
from app.logging_utils import configure_logging
from app.repository import get_feed_with_topic, insert_article, update_article_score
from app.rss import filter_entries, normalize_entry

logger = logging.getLogger(__name__)


def process_feed(feed_id: int) -> None:
    settings = load_settings()
    configure_logging(settings.log_level)

    with get_session() as session:
        feed_topic = get_feed_with_topic(session, feed_id)
        if not feed_topic:
            logger.info("feed_not_found", extra={"feed_id": feed_id})
            return
        feed, topic = feed_topic
        if not feed.is_enabled or not topic.is_enabled:
            logger.info("feed_or_topic_disabled", extra={"feed_id": feed_id, "topic_id": topic.id})
            return

        parsed = feedparser.parse(feed.url)
        entries = []
        for entry in parsed.entries:
            try:
                entries.append(normalize_entry(entry))
            except Exception as exc:
                logger.warning("entry_normalization_failed", extra={"error": str(exc), "feed_id": feed_id})

        entries = filter_entries(entries)
        if not entries:
            logger.info("no_entries_after_filter", extra={"feed_id": feed_id})
            return

        llm = build_llm(
            settings,
            provider=topic.scoring_provider,
            model=topic.scoring_model,
            temperature=Decimal(topic.scoring_temperature),
        )

        to_score: list[ScoreRequest] = []
        for entry in entries:
            payload = {
                "topic_id": topic.id,
                "feed_id": feed.id,
                "title": entry.title,
                "link": entry.link,
                "snippet": entry.summary,
                "published_at": entry.published_at,
                "categories": entry.categories,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
            article_id = insert_article(session, payload)
            if not article_id:
                logger.info("duplicate_article", extra={"link": entry.link})
                continue

            title = entry.title or ""
            summary = entry.summary or ""
            categories = ", ".join(entry.categories)
            to_score.append(
                ScoreRequest(
                    article_id=article_id,
                    title=title,
                    summary=summary,
                    categories=categories,
                )
            )

        if not to_score:
            logger.info("no_new_articles", extra={"feed_id": feed_id})
            return

        results = score_articles(
            llm,
            scoring_prompt_template=topic.scoring_prompt_template,
            requests=to_score,
            batch_size=settings.batch_size,
        )
        for result in results:
            update_article_score(session, result.article_id, result.score)
            logger.info(
                "article_scored",
                extra={"article_id": result.article_id, "score": result.score},
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Process RSS feed")
    parser.add_argument("--feed-id", type=int, required=True)
    args = parser.parse_args()
    process_feed(args.feed_id)


if __name__ == "__main__":
    main()
