from app.discord_sender import chunk_blocks


def test_chunk_blocks_respects_limit():
    blocks = ["a" * 1000, "b" * 1000, "c" * 1000]
    messages = chunk_blocks(blocks, limit=2000)

    assert len(messages) == 2
    assert all(len(message) <= 2000 for message in messages)
