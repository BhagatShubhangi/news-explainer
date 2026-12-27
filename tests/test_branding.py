import xml.etree.ElementTree as ET

import pytest
from streamlit.testing.v1 import AppTest

from styles import footer_html, icon_svg, logo_svg


@pytest.mark.parametrize("theme, text_colour", [("light", "#0B2545"), ("dark", "#F1F5F9")])
def test_logo_is_valid_svg_in_theme_colours(theme, text_colour):
    svg = logo_svg(theme)
    ET.fromstring(svg)  # raises if the SVG is malformed
    assert "What Just Happened" in svg
    assert text_colour in svg


def test_icon_is_valid_svg():
    ET.fromstring(icon_svg())


def test_footer_has_disclaimer_privacy_and_year():
    html = footer_html(2026)
    for phrase in ("AI-generated summaries", "Privacy", "Gemini", "Google News", "2026"):
        assert phrase in html
    assert 'rel="noopener noreferrer"' in html


def test_logo_and_footer_render_in_streamlit():
    script = """
import streamlit as st
from styles import footer_html, icon_svg, logo_svg, render_html
st.logo(logo_svg("light"), icon_image=icon_svg(), size="large")
render_html(footer_html(2026))
"""
    at = AppTest.from_string(script, default_timeout=30).run()
    assert not at.exception
