from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_openai import ChatOpenAI

from app.config import Settings

SCORE_PROMPT = """{scoring_prompt}

Return a JSON object exactly like {"score": 1} where score is an integer 1-10.
Title: {title}
Summary: {summary}
Categories: {categories}
"""

REPAIR_PROMPT = """Fix the score response to be valid JSON only.
Return exactly {"score": 1} with score 1-10.
Response: {response}
"""


@dataclass(frozen=True)
class ScoreRequest:
    article_id: int
    title: str
    summary: str
    categories: str


@dataclass(frozen=True)
class ScoreResult:
    article_id: int
    score: int | None


def build_llm(settings: Settings, provider: str, model: str, temperature: Decimal) -> ChatOpenAI:
    if provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required for OpenAI provider")
        return ChatOpenAI(model=model, temperature=float(temperature), api_key=settings.openai_api_key)

    if provider == "openrouter":
        if not settings.openrouter_api_key:
            raise RuntimeError("OPENROUTER_API_KEY is required for OpenRouter provider")
        return ChatOpenAI(
            model=model,
            temperature=float(temperature),
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
        )

    raise ValueError(f"Unsupported provider: {provider}")


def parse_score(response: str) -> int:
    payload = json.loads(response)
    score = payload.get("score")
    if not isinstance(score, int):
        raise ValueError("Score must be an integer")
    if score < 1 or score > 10:
        raise ValueError("Score out of range")
    return score


def score_articles(
    llm: ChatOpenAI,
    scoring_prompt_template: str,
    requests: Iterable[ScoreRequest],
    batch_size: int,
) -> list[ScoreResult]:
    prompt = PromptTemplate(
        template=SCORE_PROMPT,
        input_variables=["scoring_prompt", "title", "summary", "categories"],
    )
    repair_prompt = PromptTemplate(template=REPAIR_PROMPT, input_variables=["response"])
    parser = StrOutputParser()

    results: list[ScoreResult] = []
    batch: list[ScoreRequest] = []

    def process_batch(batch_items: list[ScoreRequest]) -> None:
        if not batch_items:
            return
        inputs = [
            {
                "scoring_prompt": scoring_prompt_template,
                "title": item.title,
                "summary": item.summary,
                "categories": item.categories,
            }
            for item in batch_items
        ]
        responses = llm.batch([prompt.format_prompt(**payload).to_messages() for payload in inputs])
        for item, response in zip(batch_items, responses):
            text = parser.invoke(response)
            try:
                score = parse_score(text)
            except Exception:
                repair_response = llm.invoke(
                    repair_prompt.format_prompt(response=text).to_messages()
                )
                repaired_text = parser.invoke(repair_response)
                try:
                    score = parse_score(repaired_text)
                except Exception:
                    score = None
            results.append(ScoreResult(article_id=item.article_id, score=score))

    for request in requests:
        batch.append(request)
        if len(batch) >= batch_size:
            process_batch(batch)
            batch = []

    process_batch(batch)
    return results
