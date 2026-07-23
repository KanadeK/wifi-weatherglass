# UI validation

The v0.1.0 interface was exercised against the running Streamlit process on 2026-07-24, not a
static mockup.

## Automated paths

`streamlit.testing.v1.AppTest` covers:

1. selecting the congested fixture, running analysis, and checking six calculated metrics,
   Cloudy state, recommendations, and all four report tabs;
2. selecting CSV upload without a file and checking the explicit error state;
3. opening a shareable `sample=roaming&period=weekly&autorun=1` state and checking the Storm
   report and seven real roaming transitions.

## Browser checks

The in-app browser exercised:

- initial empty state;
- stable and congested analyses;
- anomaly-timeline tab;
- 1440-pixel desktop layout;
- 390 × 844 mobile layout;
- automatic sidebar collapse on mobile;
- no horizontal document overflow at either breakpoint;
- unique accessible labels for the main source selector, period radios, analyze button, and
  report tabs;
- no browser console errors during the checked flows.

The stylesheet includes visible `:focus-visible` outlines and a
`prefers-reduced-motion: reduce` rule. The primary controls are native Streamlit widgets and
are keyboard-operable.

## Screenshot provenance

[`docs/assets/dashboard.png`](assets/dashboard.png) was generated from:

```bash
python scripts/capture_screenshot.py --scenario congested --period all
```

The script starts the current application, opens an installed Chromium browser at
`1600 × 1050`, waits until the calculated `Cloudy` node and a real Plotly chart are visible,
then captures the viewport. A loading skeleton or conceptual design is rejected by the file
size and visible-state gate.
