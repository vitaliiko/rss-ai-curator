from __future__ import annotations

from datetime import datetime
from typing import Iterable, Sequence

from sqlalchemy import and_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Article, Feed, Topic


def get_feed_with_topic(session: Session, feed_id: int) -> tuple[Feed, Topic] | None:
    stmt = select(Feed, Topic).join(Topic, Feed.topic_id == Topic.id).where(Feed.id == feed_id)
    result = session.execute(stmt).first()
    if not result:
        return None
    return result[0], result[1]


def get_topic(session: Session, topic_id: int) -> Topic | None:
    return session.get(Topic, topic_id)


def insert_article(session: Session, payload: dict) -> int | None:
    stmt = (
        insert(Article)
        .values(**payload)
        .on_conflict_do_nothing(index_elements=["link"])
        .returning(Article.id)
    )
    result = session.execute(stmt).scalar_one_or_none()
    return result


def update_article_score(session: Session, article_id: int, score: int | None) -> None:
    stmt = select(Article).where(Article.id == article_id)
    article = session.execute(stmt).scalar_one()
    article.score = score
    article.scored_at = datetime.utcnow()
    article.updated_at = datetime.utcnow()


def fetch_unsent_scored_articles(session: Session, topic_id: int, threshold: int) -> Sequence[Article]:
    stmt = (
        select(Article)
        .where(
            and_(
                Article.topic_id == topic_id,
                Article.sent_to_discord.is_(False),
                Article.score.is_not(None),
                Article.score >= threshold,
            )
        )
        .order_by(Article.published_at.asc().nulls_last(), Article.created_at.asc())
    )
    return session.execute(stmt).scalars().all()


def mark_articles_sent(session: Session, article_ids: Iterable[int]) -> None:
    if not article_ids:
        return
    session.execute(
        text(
            "UPDATE articles SET sent_to_discord = true, sent_at = now(), updated_at = now() WHERE id = ANY(:ids)"
        ),
        {"ids": list(article_ids)},
    )
