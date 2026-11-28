<div align="center">
  <img src="assets/logo.png" alt="VAYU AI logo" width="150" />
  <h1>VAYU AI</h1>
  <p><strong>Breathe Better. Live Smarter. Act Greener.</strong></p>
  <p>A Generative AI-powered environmental intelligence platform for families and communities.</p>
  <p>
    <img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB" />
    <img alt="Streamlit" src="https://img.shields.io/badge/Frontend-Streamlit-FF4B4B" />
    <img alt="Gemini" src="https://img.shields.io/badge/GenAI-Google%20Gemini-0D9488" />
    <img alt="Open-Meteo" src="https://img.shields.io/badge/Data-Open--Meteo-087F65" />
  </p>
</div>

## Overview

VAYU AI helps families and communities navigate severe winter smog and urban air pollution by translating outdoor air-quality estimates into practical, personalised everyday decisions. Instead of simply displaying an AQI reading, the platform combines environmental data, lifestyle preferences and Generative AI to explain what users can do, why it matters, and how alternative choices may reduce pollution exposure or emissions.

## Problem statement

Urban air pollution can make everyday decisions about commuting, outdoor activities, household ventilation and family protection difficult. Generic advisories may not account for a person's location, routine, budget or household needs. VAYU AI aims to bridge this information-to-action gap with accessible, context-aware guidance and transparent impact explanations.

## Key features

| Module | Functionality |
| --- | --- |
| **Home** | Branded landing page, glassmorphism, animated graphics and interactive navigation. |
| **Air Intelligence** | Current US AQI estimates, pollutant breakdown, interactive forecasts, animated AQI category visualisations and a geographical map. |
| **AI Companion** | Gemini-powered recommendations tailored to the selected location, environmental conditions, lifestyle, transport, household needs and budget. AI responses can be requested in English, Bengali or Hindi. |
| **Smart Routine** | Compares hourly AQI forecasts within preferred activity hours and suggests relatively lower-pollution periods. |
| **Indoor Guardian** | Identifies self-reported indoor pollution sources and offers practical alternatives with impact explanations. |
| **Family Shield** | Precautions for children, older adults and people with respiratory sensitivity. |
| **EcoImpact** | Interactive comparison of estimated commuting CO₂ emissions using editable assumptions. |
| **Community** | Self-reported clean-air challenges, session-based EcoPoints, achievement levels and community action ideas. |
| **About Us** | Project purpose, methodology and developer attribution. |

Additional capabilities include worldwide city search subject to data coverage, permission-based browser geolocation, multiple map styles on supported Plotly versions, downloadable guidance and forecasts, session-level AI caching, and a clearly labelled synthetic demonstration mode.

## System architecture

```mermaid
flowchart TD
    U[User and lifestyle preferences] --> UI[Streamlit interface]
    L[City search or consent-based device location] --> UI
    UI --> AQ[Air quality service]
    AQ --> OM[Open-Meteo / CAMS estimates]
    OM --> AQ
    AQ --> UI
    UI --> C[Environmental context and user profile]
    C --> G[Gemini primary model]
    G -->|Available response| R[Personalised recommendations]
    G -->|Eligible service or quota error| B[Configured backup model]
    B -->|Available response| R
    B -->|Unavailable| F[Clearly labelled rule-based guidance]
    UI --> D[Deterministic routine and impact tools]
    R --> UI
    F --> UI
    D --> UI
```

### Generative AI approach

1. The application retrieves model-based outdoor air-quality estimates for the selected location.
2. It constructs structured context from the environmental data, user question and selected preferences.
3. With user consent, the context is passed to Gemini with system instructions for relevant, practical, evidence-aware recommendations.
4. Recommendations explain actions, reasoning, alternatives and their qualitative exposure or emissions impact.
5. Identical requests are reused within the session. The backend supports configured model failover for eligible errors, while separate rule-based guidance remains available when AI generation fails.

The application does not train its own foundation model. It uses the Gemini API with context grounding and prompt engineering.

## Technology stack

- **Frontend:** Streamlit, HTML, CSS and JavaScript
- **Backend:** Python 3.11
- **Generative AI:** Google Gemini API (`google-genai`)
- **Environmental data:** Open-Meteo Air Quality and Geocoding APIs; CAMS model estimates
- **Data processing and visualisation:** pandas and Plotly
- **Location:** Browser Geolocation API with a custom Streamlit component
- **Configuration:** python-dotenv
- **Image handling:** Pillow

## Project structure

```text
VayuAI/
├── app.py                    # Application interface and interactive tools
├── assets/
│   ├── logo.png              # VAYU AI branding
│   └── hero.jpg              # Optional landscape background
├── modules/
│   ├── __init__.py
│   ├── gps.py                # Streamlit geolocation connector
│   └── gps_widget/
│       └── index.html        # Browser geolocation component
├── services/
│   ├── __init__.py
│   ├── air_quality.py        # Geocoding and air-quality API integration
│   └── ai_assistant.py       # Gemini integration and model failover
├── .streamlit/
│   └── config.toml           # Visual theme and settings
├── .env.example             # Public configuration template
├── .gitignore
├── requirements.txt
└── README.md
```

The actual `.env` file is created locally and must never be committed. Optional assets and development files may vary.

## Installation and execution

### 1. Prerequisites

- Python 3.11 (developed using Python 3.11.6)
- Internet access for live environmental data, map tiles and Gemini
- A Gemini API key for personalised AI generation (not required for the basic demo and deterministic tools)

Clone or download this repository, then open its root folder in a terminal.

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Configure Gemini

Obtain an API key from [Google AI Studio](https://aistudio.google.com/apikey). Copy `.env.example` to a new file named `.env` in the project root.

```dotenv
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-4-hydrogen
GEMINI_BACKUP_MODEL=gemini-3.8-flash
```

The model IDs above reflect the development configuration. Select exact model IDs supported by your API project and available quota if these models are unavailable. Do not share or commit your real key.

### 4. Launch the application

```bash
python -m streamlit run app.py --server.port 8503
```

Open **http://localhost:8503** in a browser.

## Usage and demonstration

- Explore the homepage and navigation. Demo mode uses explicitly labelled synthetic Kolkata data and does not need a live air-quality request.
- To retrieve actual model estimates, disable Demo mode, search for a city, confirm the result and click **Load / refresh local air quality**.
- Alternatively, select **Use Device Location** and grant browser location permission before loading local air quality.
- Set occupation, transport, household requirements, budget and preferred AI response language in the sidebar.
- Open **AI Companion**, choose a goal, provide optional context and consent to sending the selected profile and context to Gemini before generating a plan.
- Explore Smart Routine, Indoor Guardian, Family Shield, EcoImpact and Community using the top navigation.

Device geolocation generally requires localhost or HTTPS and browser/OS permissions. It can also be affected by embedded-component permission policies. If permission is denied or location cannot be determined, use manual city search. The map and live estimates require connectivity.

## Environmental impact methodology

EcoImpact compares operational transport emissions using a transparent scenario calculation:

```text
Weekly emissions (kg CO₂) = round-trip distance (km)
                            × commuting trips per week
                            × emission factor (kg CO₂/passenger-km)

Estimated weekly savings = baseline emissions − alternative emissions
Estimated annual savings = weekly savings × 52
```

Default emission factors are illustrative and editable; they are not verified local transport factors. Actual emissions depend on vehicle type, fuel, electricity generation, occupancy and travel patterns. The annual calculation assumes 52 identical weeks. Walking and cycling are assigned zero direct operational transport emissions, not zero lifecycle emissions.

The calculator does not convert CO₂ savings into an AQI reduction or claim a numerical health benefit. Exposure reduction and emissions reduction are distinct outcomes. Indoor Guardian uses a source checklist rather than measured indoor AQI, and EcoPoints are motivational rather than verified environmental savings.

## Reliability, privacy and responsible AI

- No user API key is embedded in the source repository.
- Device location is requested through browser permission; rounded coordinates are sent to Open-Meteo when loading air data. Manual city search remains available.
- AI requests require explicit consent; selected lifestyle and household context and the question are sent to Gemini. Users should avoid entering names, private medical information or other sensitive details.
- AI responses are cached within the session to limit duplicate requests. Model failover and non-AI fallback guidance help handle service interruptions and quota restrictions.
- Demo readings are synthetic and must not be used as real-world measurements.
- Community progress is session-based; there is no shared leaderboard or verified environmental reward system.

## Data sources and limitations

- [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api)
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [AirNow – AQI Basics](https://www.airnow.gov/aqi/aqi-basics/)
- [US EPA – Indoor Air Quality](https://www.epa.gov/indoor-air-quality-iaq)
- [Central Pollution Control Board (India)](https://cpcb.nic.in/)
- [Google Gemini API documentation](https://ai.google.dev/gemini-api/docs)

Outdoor pollution readings and forecasts are model estimates, not direct neighbourhood-level sensor measurements. The application uses the **US AQI** scale, which differs from India's CPCB National AQI. Map markers represent selected locations, not a validated pollution heatmap. Animated particles and skylines are illustrative. AI responses may contain errors, and lower forecast AQI does not guarantee safe outdoor conditions.

VAYU AI is an environmental decision-support prototype, not a medical diagnostic tool. Follow official local advisories and professional medical guidance where appropriate.

## Future scope

- Improve device-location compatibility across browsers and deployment environments.
- Integrate validated local monitoring-station data and regional pollution comparisons.
- Introduce persistent user progress and optional, privacy-conscious community collaboration.
- Incorporate documented regional emission factors and further accessibility improvements.
- Conduct broader usability testing and independent validation of recommendations.

## Developer

**Nilaksha Sinha Roy**  
Designed and developed VAYU AI.

---

<div align="center">
  <strong>Your Air. Your Health. Your Future.</strong>
</div>
## Code Quality and Testing

- Zero Ruff linting errors.
- Consistent Python code formatting.
- 65 automated tests passed with zero failures.
- 100% statement coverage of the decision-logic module.
- Improved exception handling and secure logging.
- Removal of redundant application files.
- High-contrast and reduced-motion accessibility modes.
- Automated testing through GitHub Actions.