<div align="center">
  <img src="docs/assets/neo-screener-cover.svg" alt="Neo Screener: financial data, NLP and risk analytics, experimental prototype" width="100%" />
</div>

# Neo Screener

**An experimental financial-risk dashboard combining market data, NLP, and portfolio analytics.**

[Source code](https://github.com/HOWITTZER99/neo_screener) · [API](src/api/main.py) · [Dashboard](src/api/dashboard.py) · [Risk logic](src/risk)

> **Project status: prototype.** Some code paths are incomplete and an end-to-end run has not been independently verified. This repository is not a production trading, investment, or risk-management system.

## Why this project?

Risk assessment often involves disconnected inputs: price history, regulatory disclosures, natural-language sentiment, and portfolio statistics. Neo Screener explores how those signals could be placed behind one Python API and a simple dashboard.

## Architecture

```mermaid
flowchart LR
  U[Streamlit dashboard] --> A[FastAPI]
  A --> P[yfinance price loader]
  A --> S[SEC disclosure loader]
  S --> N[FinBERT sentiment]
  A --> R[Historical VaR]
  A --> O[Portfolio optimiser]
  P --> D[(Local Parquet cache)]
  R --> D
  O --> D
```

## Implemented source modules

| Area | Implementation | Notes |
| --- | --- | --- |
| Price ingestion | [`src/data/price_loader.py`](src/data/price_loader.py) | Uses yfinance and writes Parquet |
| API | [`src/api/main.py`](src/api/main.py) | `/prices`, `/var`, `/weights`, `/sentiment` |
| Web dashboard | [`src/api/dashboard.py`](src/api/dashboard.py) | Streamlit UI for API endpoints |
| Sentiment | [`src/nlp/finbert_service.py`](src/nlp/finbert_service.py) | FinBERT inference on supplied text |
| Risk | [`src/risk/var_calc.py`](src/risk/var_calc.py) | Historical VaR using an equal-weight return series |
| Optimisation | [`src/risk/optimiser.py`](src/risk/optimiser.py) | Maximum-Sharpe optimisation; annualization needs validation |
| Disclosures | [`src/data/text_loader.py`](src/data/text_loader.py) | Experimental SEC data retrieval, needs validation |

## Historical VaR: what the number means

[`hist_var`](src/risk/var_calc.py) estimates **historical Value at Risk** from the price data in `data/raw_prices.parquet` (or a supplied Parquet path). Its current calculation:

1. Selects the `Close` columns, computes each asset's percentage price change, and drops dates with missing returns.
2. Takes the simple **equal-weight average** of the remaining asset returns on each date.
3. Returns `-percentile(returns, 100 * (1 - alpha))`, rounded to four decimal places. The default `alpha=0.95` uses the **5th percentile**.

For example, with five equally weighted portfolio returns of `[-0.04, -0.02, 0.01, 0.03, 0.05]`, NumPy's default linear interpolation gives a 5th percentile of `-0.036`. The function therefore reports `0.036`, interpreted as an **estimated 3.6% loss threshold per observation period**. This is a calculation example, not a forecast or backtested result.

**Important limitations:** The period is determined by the input data frequency (typically daily), not automatically annualized. The result is a fraction, not a percent; `0.036` means 3.6%. Equal weights are assumed regardless of any portfolio weights elsewhere in the app. The implementation rejects `alpha` outside the open interval `(0, 1)` and empty return series, but does not enforce a nonnegative result; an all-positive sample can produce a negative VaR. With small or biased historical samples, the percentile is especially unstable. VaR is **not a maximum possible loss** and does not quantify losses beyond the selected percentile. Do not use this prototype metric for trading or risk limits without data validation, unit tests, and backtesting.

## Local development

Requires Python 3.10+ and network access for market data and model weights.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

uvicorn src.api.main:app --reload
# In a second terminal with the environment activated:
streamlit run src/api/dashboard.py
```

Browse the API documentation at `http://127.0.0.1:8000/docs` and the dashboard at `http://localhost:8501`.

**Important:** imports initialize FinBERT on API startup, potentially downloading model weights and consuming memory. The data and SEC disclosure endpoints require working upstream services. These commands are the intended developer entry points, not a guarantee all endpoints currently succeed.

## Running tests

From the repository root, with the local development environment activated:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Check the final test summary for skipped tests as well as failures. The pandas-based numerical tests are skipped when pandas is unavailable, so a successful exit alone does not establish numerical correctness. For financial-model changes, run with the project dependencies installed and confirm those tests actually execute.

The [daily repository reports](docs/daily_checks/) record syntax, compilation and unit-test results for a specific baseline commit. They do not establish end-to-end API functionality or financial accuracy.

## Known limitations and planned improvements

- **SEC disclosures:** replace/validate the `EntityRiskFactors` company-concept request in `text_loader.py` against actual EDGAR 10-K filings; add a compliant descriptive User-Agent, request backoff, caching, and reproducible fixture tests.
- **Portfolio weights:** `optimiser.py` calls `EfficientFrontier.max_sharpe()` before returning cleaned weights. It currently supplies unannualized per-observation arithmetic mean returns and covariance; these are not aligned with an annual risk-free rate for daily price data. Standardize annualization and the risk-free-rate convention, and validate the resulting weights before relying on them.
- **Reliability:** add schema validation, external API error handling, unit/integration tests, CI, dependency pinning, and Docker configuration.
- **Evaluation:** publish data-source provenance, a fixed-ticker benchmark, latency/cost measurements, sentiment evaluation, and failures.
- **Interpretability:** explain the meaning and limitations of FinBERT confidence and of historical VaR, and separate investment signals from raw metrics.

## Engineering roadmap

1. Make one deterministic end-to-end run pass using recorded SEC and pricing fixtures.
2. Implement validated portfolio optimisation and unit tests.
3. Add caching, typed API responses, structured logs, and CI.
4. Benchmark FastAPI performance and compare FinBERT with at least one alternative.
5. Add a deployable demo, architecture screenshots, and a short results report.

## Tech

Python · FastAPI · Streamlit · PyTorch/Transformers · FinBERT · Pandas · yfinance · PyPortfolioOpt · Parquet

**Disclaimer:** Educational prototype only; not financial advice. No portfolio performance or predictive accuracy is asserted.
