from app.rss import normalize_entry


def test_normalize_entry_extracts_fields():
    entry = {
        "title": "Hello",
        "link": "https://example.com/article",
        "summary": "Summary",
        "published_parsed": (2024, 1, 2, 3, 4, 5, 0, 0, 0),
        "tags": [{"term": "AI"}, {"term": "ML"}],
    }
    normalized = normalize_entry(entry)

    assert normalized.title == "Hello"
    assert normalized.link == "https://example.com/article"
    assert normalized.summary == "Summary"
    assert normalized.categories == ["AI", "ML"]
    assert normalized.published_at is not None
