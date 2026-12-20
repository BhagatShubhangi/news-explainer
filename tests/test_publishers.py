import pytest

from publishers import canonical_publisher


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("BBC News", "BBC"),
        ("BBC World", "BBC"),
        ("The Times of India", "Times of India"),
        ("timesofindia.indiatimes.com", "Times of India"),
        ("ndtv.com", "NDTV"),
        ("The Hindu", "The Hindu"),
        ("Indian Express", "The Indian Express"),
        ("The New Indian Express", "The New Indian Express"),
        ("Mint", "Livemint"),
        ("AP News", "Associated Press"),
        ("Some Local Paper", "Some Local Paper"),
        ("", "Unknown"),
        (None, "Unknown"),
    ],
)
def test_canonical_publisher(raw, expected):
    assert canonical_publisher(raw) == expected
