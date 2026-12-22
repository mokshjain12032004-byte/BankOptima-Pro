# BankOptima Pro
Dynamic Portfolio Optimization and Risk Analytics for the Indian Banking Sector

**Financial Analytics | MBA 2025–2027 | NMIMS Bengaluru**

**Instructed by Dr Neha Chhabra Roy**

Project team: Ankit Raj, Chirag Ligam, Gazal Bordia, Moksh Jain, Shweta Rajesh, Yadnya Patil.

BankOptima Pro is an independently authored banking-focused extension inspired by the FINA Template by Joshith Gopidi (2026), MIT License, available at https://github.com/JOS-RE/fin-app-tutorial. This is an independent academic project; original teaching-template attribution is retained. The university logo was supplied by the project team; this is not an official university service.

## Launch
Use Python 3.12. Install with `pip install -r requirements.txt` from the repository root and run `streamlit run app.py`. For Streamlit Community Cloud, choose repository `mokshjain12032004-byte/BankOptima-Pro`, branch `main` (or your chosen branch), main file path `app.py`.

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

## Version 2.0: Financial econometrics

- Home page with the supplied NMIMS logo, all six members and instructor credit.
- ARMA(p,q) via ARIMA(p,0,q) on percentage log returns; ARIMA(p,d,q) on adjusted closing prices. Admissible parameters are selectable. ADF, ACF/PACF, AIC/BIC, parameter estimates, residuals and Ljung–Box diagnostics. Fixed-origin 80/20 holdout with naive baseline, MAE/RMSE, and price-only MAPE. Refit the selected model on the full history for future forecasts and 95% prediction intervals.
- ARCH(p) and GARCH(p,q) fitted on percentage log returns with constant mean and normal innovations. ARCH-LM before and after fitting, conditional daily volatility, analytic multi-step variance and volatility forecasts, AIC/BIC, parameter and persistence diagnostics.
- Future observations are trading-step indices, not calendar dates. Missing observations are not imputed in the econometric module; successive available observations are treated as successive model steps. Unstable or nonconvergent estimates are flagged. Forecasts are model-dependent, uncertain and not recommendations. ARCH/GARCH are full-sample fitted volatility estimates, not held-out validation.
- New chart palette, animated gradient, hover transitions and two allocation donut charts.
- Separate model workbooks export forecasts and diagnostics.

## Verification
8 automated tests passed; mock-data Streamlit UI smoke tests passed for all four models, Home and portfolio dashboard; actual SBI data (247 observations) was retrieved and all four models converged on tested orders. Public deployment requires the owner to upload these files and check Sharing settings.

## Version 3.0 — ARDL and algorithmic trading
- **ARDL**: selected bank and one to five market/commodity/currency factor series, daily common observations or completed interior months, log positive prices, ADF classification, uniform p and q or common-sample AIC/BIC grid search, in-sample fitted values, UECM representation, case-3 bounds test when the dependent series is screened I(1), short-run coefficients, conditional long-run elasticities and residual Ljung–Box test. An unresolved/possible I(2) series blocks level-model estimation. ADF screening is not proof and cointegration requires economic/statistical validation. Long-run estimates are explicitly conditional when bounds or adjustment are unsupported. No causal claim or actual out-of-sample ARDL forecast. Factors: Nifty Bank, Nifty 50, USD/INR, Brent crude and gold futures; futures prices are rolling proxies and currencies differ. Monthly boundary months are conservatively omitted; daily complete-case data can have gaps.
- **Algorithmic trading**: SMA/EMA crossover, RSI, MACD and Bollinger Bands. Long/cash only, signals based on observations through close t, hypothetical execution at next available adjusted close, returns accrue from the following interval. Entry and exit costs in basis points, equal-period buy-and-hold benchmark, cash earns zero, no leverage, taxes or final liquidation. Equity, drawdown, metrics, trade ledger and closed-trade win rate. A close-based adjusted-price simulation is not execution-quality stock data; past results and chosen parameters are not predictive evidence.
- Both modules offer separate Excel workbooks with actual settings and results.
- Corrected contrast design uses explicit white metric cards and navy text and native Streamlit chart and toolbar colors.
