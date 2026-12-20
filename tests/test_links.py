import pytest

from styles import http_only, safe_url


@pytest.mark.parametrize(
    "bad", ["javascript:alert(1)", "  JAVASCRIPT:alert(1)", "data:text/html,hi", "//evil.com", "/relative", "", None]
)
def test_non_http_links_become_hash(bad):
    assert http_only(bad) == "#"
    assert safe_url(bad) == "#"


def test_http_links_pass_and_are_escaped():
    assert http_only("https://a.com/x") == "https://a.com/x"
    assert safe_url("https://a.com/x?a=1&b=2") == "https://a.com/x?a=1&amp;b=2"
    assert "<script>" not in safe_url('https://a.com/"><script>x</script>')
