from ingest import NewsIngestor

chunk = NewsIngestor.chunk_text  # does not use self


def test_short_text_is_one_chunk():
    assert chunk(None, "A short article.") == ["A short article."]


def test_paragraphs_are_grouped_up_to_the_word_limit():
    paragraphs = "\n".join(" ".join(["word"] * 60) for _ in range(5))
    chunks = chunk(None, paragraphs, max_words=130, overlap_words=10)
    assert len(chunks) >= 2
    assert all(len(c.split()) <= 130 + 10 for c in chunks)


def test_overlap_repeats_the_end_of_the_previous_chunk():
    p1 = " ".join(f"a{i}" for i in range(100))
    p2 = " ".join(f"b{i}" for i in range(100))
    first, second = chunk(None, f"{p1}\n{p2}", max_words=100, overlap_words=5)[:2]
    assert second.split()[:5] == first.split()[-5:]


def test_empty_text_does_not_crash():
    assert chunk(None, "") == [""]
