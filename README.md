# RSS AI Curator

Production-ready Python application that ingests RSS feeds, scores articles via LLMs, and sends selected items to Discord.

## Requirements

- Python 3.12+
- PostgreSQL 16+
- Docker (optional)
- Kubernetes (optional)

## Configuration

Environment variables:

- `DATABASE_URL` (required)
- `LOG_LEVEL` (optional, default `INFO`)
- `BATCH_SIZE` (optional, default `10`)
- `DEFAULT_TIMEZONE` (optional, default `UTC`)
- `OPENAI_API_KEY` (optional, required for OpenAI provider)
- `OPENROUTER_API_KEY` (optional, required for OpenRouter provider)
- `OPENROUTER_BASE_URL` (optional, default `https://openrouter.ai/api/v1`)

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

## Apply migrations

```bash
psql "$DATABASE_URL" -f migrations/001_init.sql
```

## Run processors manually

```bash
python -m app.rss_processor --feed-id 1
python -m app.discord_sender --topic-id 1
```

## Docker

Build and run the image:

```bash
docker build -t rss-ai-curator:latest .
docker run --rm -e DATABASE_URL=... rss-ai-curator:latest python -m app.rss_processor --feed-id 1
```

## Kubernetes

See the manifests in `k8s/` for sample ConfigMap, Secret, and CronJob templates. Replace the `feed-id`, `topic-id`, and image placeholders as needed.

```bash
kubectl apply -f k8s/
```
