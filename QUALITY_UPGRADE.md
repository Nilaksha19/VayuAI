# VAYU AI — Quality upgrade

This update is based on the previously supplied `VayuAI_Navigation_app.py`. It retains the existing API services, logo, GPS component, nine pages and navigation.

## Install

Back up `app.py` outside the repository. Copy the contents of this archive into the repository root; replace only `app.py` and keep the existing `modules` and `tests` folders (merge, do not delete them). Keep `.env`, `services`, `assets`, and `.streamlit` unchanged.

```powershell
python -m pip install -r requirements-dev.txt
python -m py_compile app.py modules/quality_logic.py
python -m pytest -v tests/test_quality_logic.py tests/test_quality_app.py
python -m pytest tests/test_quality_logic.py --cov=modules.quality_logic --cov-report=term-missing
python -m streamlit run app.py --server.port 8503
```

## Testing

- Logic tests cover AQI category boundaries, invalid data, missing/malformed forecasts, chronological filtering, activity windows, GPS coordinate validation and rounding, emissions scenarios and fallback guidance. The application calls these same functions.
- Streamlit integration tests cover all nine pages in synthetic demo mode, accessibility preferences, AI consent, session caching and simulated API failure. They do not use live API credentials.
- GitHub Actions runs both new test files on push and pull requests. Existing tests are not overwritten. Run and inspect them separately if nonempty.
- Local validation: 53 logic cases passed; 100% statement coverage of `modules/quality_logic.py` only. Streamlit unavailable in authoring environment: integration tests skipped there. Do not claim full app coverage or a passing CI run until actually verified.

## Accessibility

Sidebar > Accessibility preferences offers reduced animations and high contrast / larger text. OS reduced-motion preference is honoured. Keyboard focus outlines and navigation target sizes are enhanced; map, AQI and forecast charts have textual alternatives, and forecast tables can be expanded.

Manual checks (record actual results):
- Keyboard-only Tab / Shift+Tab and arrow navigation; visible focus and no trapped focus.
- Windows Narrator or NVDA: form labels, page headings, chart alternatives and active navigation.
- Browser zoom 200% and mobile viewport: no missing content or overlapping navigation.
- Both accessibility preferences, including disabling animations during achievement celebrations.
- Live city search, denied GPS permission fallback and Gemini generation.
- Run browser Lighthouse or axe if available; fix reported failures.

The modifications support accessibility but do not establish WCAG conformance. No claim of evaluator score improvement is guaranteed.
