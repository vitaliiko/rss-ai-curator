CREATE TABLE IF NOT EXISTS topics (
    id BIGSERIAL PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    scoring_prompt_template TEXT NOT NULL,
    score_threshold INT NOT NULL DEFAULT 7,
    scoring_provider TEXT NOT NULL,
    scoring_model TEXT NOT NULL,
    scoring_temperature NUMERIC(4,2) NOT NULL DEFAULT 0,
    discord_webhook_url TEXT NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS feeds (
    id BIGSERIAL PRIMARY KEY,
    topic_id BIGINT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    cron TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS articles (
    id BIGSERIAL PRIMARY KEY,
    topic_id BIGINT NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    feed_id BIGINT NULL REFERENCES feeds(id) ON DELETE SET NULL,
    title TEXT,
    link TEXT NOT NULL,
    snippet TEXT,
    published_at TIMESTAMPTZ,
    categories JSONB,
    score INT,
    scored_at TIMESTAMPTZ,
    sent_to_discord BOOLEAN NOT NULL DEFAULT FALSE,
    sent_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_articles_link UNIQUE (link)
);

CREATE INDEX IF NOT EXISTS idx_articles_topic_score_unsent
    ON articles (topic_id, score)
    WHERE sent_to_discord = FALSE AND score IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_articles_topic_published
    ON articles (topic_id, published_at, created_at);
