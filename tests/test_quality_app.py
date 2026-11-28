"""Streamlit integration tests. Synthetic data and mocked AI, never paid API calls."""

import sys
from pathlib import Path
from types import ModuleType

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"
PAGES = [
    "Home",
    "Overview",
    "AI Companion",
    "Smart Routine",
    "Indoor Guardian",
    "Family Shield",
    "EcoImpact",
    "Community",
    "About Us",
]


def open_app():
    return AppTest.from_file(str(APP), default_timeout=40).run()


def select_page(at, page):
    at.radio(key="navigation").set_value(page).run()
    assert not at.exception, [x.message for x in at.exception]
    return at


@pytest.mark.parametrize("page", PAGES)
def test_demo_page_renders(page):
    select_page(open_app(), page)


def test_accessibility_preferences():
    at = open_app()
    at.toggle(key="reduce_motion").set_value(True).run()
    at.toggle(key="high_contrast").set_value(True).run()
    assert not at.exception
    assert at.session_state["reduce_motion"] is True
    assert at.session_state["high_contrast"] is True


def test_ai_consent_and_cached_response(monkeypatch):
    calls = []
    fake = ModuleType("services.ai_assistant")

    def generate_advice(*args):
        calls.append(args)
        return "Mock personalised plan: avoid unnecessary indoor burning."

    fake.generate_advice = generate_advice
    monkeypatch.setitem(sys.modules, "services.ai_assistant", fake)
    at = select_page(open_app(), "AI Companion")
    button = next(b for b in at.button if "Generate my clean-air plan" in b.label)
    assert button.disabled
    next(c for c in at.checkbox if "I agree" in c.label).check().run()
    next(b for b in at.button if "Generate my clean-air plan" in b.label).click().run()
    assert not at.exception and len(calls) == 1
    next(b for b in at.button if "Generate my clean-air plan" in b.label).click().run()
    assert not at.exception and len(calls) == 1
    assert any("Mock personalised plan" in m.value for m in at.markdown)


def test_ai_failure_fallback(monkeypatch):
    fake = ModuleType("services.ai_assistant")

    def fail(*args):
        raise RuntimeError("Mock outage")

    fake.generate_advice = fail
    monkeypatch.setitem(sys.modules, "services.ai_assistant", fake)
    at = select_page(open_app(), "AI Companion")
    next(c for c in at.checkbox if "I agree" in c.label).check().run()
    next(b for b in at.button if "Generate my clean-air plan" in b.label).click().run()
    assert not at.exception
    assert any("AI service unavailable" in w.value for w in at.warning)
    assert any("not AI-generated" in m.value for m in at.markdown)
