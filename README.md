# Pricing the Breach

How do stock markets react when companies disclose a material cybersecurity incident on SEC Form 8-K Item 1.05?
Research for a CyAD 2027 Summit proposal (NCyTE Center).

## Pipeline

```
make setup   # create .venv and install requirements
make all     # events -> prices -> analysis -> site
```

| Step | Script | Output |
|---|---|---|
| Events | `src/fetch_events.py` | `data/processed/events.csv` (original 8-K Item 1.05 filings), `amendments.csv` |
| Prices | `src/fetch_prices.py` | `data/processed/prices.csv` (Yahoo daily adjusted closes + SPY) |
| Analysis | `src/analyze.py` | `results/` — event study (CARs), GARCH(1,1)-t volatility ratios, GARCH-X event dummy, placebo test, sector and guidance splits, figures |
| Site | `src/build_site.py` | `docs/` — GitHub Pages site (set Pages source to `main` / `docs`) |

## Notes
- SEC asks automated clients to send a contact in the User-Agent: edit `UA` in `src/fetch_events.py` before heavy use.
- Sectors are mapped from SIC codes to CISA critical infrastructure sectors approximately (`cisa_sector`).
- Main sample excludes microcaps (price < $5 before the event).
- Not investment advice.
