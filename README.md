# BankOptima Pro
Dynamic Portfolio Optimization and Risk Analytics for the Indian Banking Sector

**MBA Finance class project — Moksh Jain, NMIMS Bengaluru**

BankOptima Pro is an independently authored banking-focused extension inspired by the FINA Template by Joshith Gopidi (2026), MIT License, available at https://github.com/JOS-RE/fin-app-tutorial. Retain the original fork's LICENSE and README. The original app and modules are unchanged.

## Launch
Use Python 3.12. Install with `pip install -r bankoptima/requirements.txt` from the repository root and run `streamlit run bankoptima/app.py`. For Streamlit Community Cloud, choose repository `mokshjain12032004-byte/fin-app-tutorial`, branch `main` (or your chosen branch), main file path `bankoptima/app.py`.

## Features
- 25 Indian banks from 3 peer groups: PSU, private and small finance.
- Daily Yahoo Finance adjusted closing prices, selectable 1-, 3-, 5-, 10-year and custom date horizons. No API key.
- Explicit coverage checks, minimum 60 aligned daily returns, no filling missing prices; optional shorter history with warning.
- Equal weight, minimum variance, maximum Sharpe, maximum return, target expected return with long-only fully invested weights and per-stock allocation cap.
- Simulated risk-return cloud, constrained efficient frontier, capital allocation line between cash and tangency portfolio.
- Price/normalized trend charts, stock metrics, cumulative portfolio returns, weight allocation and INR illustration.
- Annualized covariance, correlation, Sharpe, Sortino, downside-related risk, VaR/CVaR, drawdown, CAGR, benchmark beta, Jensen alpha, Treynor, information ratio where data available.
- Nifty Bank price index comparison (not TRI). Held-out chronological 70/30 training/test split, weights trained prior to evaluation.
- One-year vs five-year comparison on the same eligible banks, ending on the same date.
- Excel and CSV export with data, calculated metrics, weights, frontier, settings and optional comparison.

## Methodology & limitations
Returns are adjusted-close percentage changes. Annualized arithmetic mean = daily mean x 252; standard deviation x sqrt(252). Covariance = daily covariance x 252. CAGR uses 252 observations per year. Historical loss VaR at 95% is the nonnegative negative fifth percentile; CVaR is the nonnegative negative average of tail returns. Downside deviation uses daily risk-free threshold. Sharpe and Sortino use the annual arithmetic mean minus user-supplied annual risk-free rate. Drawdown includes the initial value of 1.

The optimizer uses SLSQP; max-return uses linear programming; max-Sharpe multi-start is not a guaranteed global solver. All models are long-only and fully invested. Portfolio returns assume constant target weights (daily rebalancing with no trading costs or taxes). The held-out test fixes the target allocation on training observations, and evaluates on later dates; it is not a rolling backtest. Current bank selection creates survivorship bias. The Nifty Bank price index excludes dividend reinvestment while adjusted stock prices may include it. Benchmark metrics use common dates; risk metrics are based on aligned stock history. Annualized historical means are not forecasts.

The full-horizon check accepts first/last observations within 10 calendar days of boundaries, requires 90% coverage of available market observations and at least 60 prices. Missing prices and their immediately following return are excluded, not filled. A newly listed bank may not be eligible for 5 or 10 years. The 1Y vs 5Y comparison deliberately uses only a common eligible universe. Market-feed delay, temporary rate limits and changes in listing are possible. The clearly marked synthetic demonstration mode uses generated rather than actual data; it is opt-in and never used automatically.

This project is educational, not investment advice.
