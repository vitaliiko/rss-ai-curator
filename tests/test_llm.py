import pytest

from app.llm import parse_score


def test_parse_score_valid():
    assert parse_score('{"score": 8}') == 8


def test_parse_score_invalid():
    with pytest.raises(ValueError):
        parse_score('{"score": 42}')
