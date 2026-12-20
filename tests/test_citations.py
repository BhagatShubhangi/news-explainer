from rag import find_invalid_citations


def test_valid_citations_pass():
    assert find_invalid_citations("A [Source 1] and B [Source 3].", 3) == []


def test_out_of_range_citations_are_reported():
    assert find_invalid_citations("A [Source 1] B [Source 9] C [Source 0]", 4) == [0, 9]


def test_no_citations_is_not_an_error():
    assert find_invalid_citations("No sources cited.", 3) == []
