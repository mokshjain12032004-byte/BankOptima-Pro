"""Interactive ARDL and algorithmic trading research labs."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from engine import BANKS
from advanced import FACTORS,STRATEGIES,demo_factors,aligned_logs,fit_ardl,trading
from econometrics_ui import plot,download

@st.cache_data(max_entries=18,show_spinner=False)
def cached_ardl(data,p,q,mode,maxlag):
    return fit_ardl(data,p,q,mode,maxlag)

@st.cache_data(max_entries=24,show_spinner=False)
def cached_trade(prices,kind,fast,slow,period,low,high,width,fee,capital,rf):
    return trading(prices,kind,fast,slow,period,low,high,width,fee,capital,rf)

def inputs(today,ardl):
    source=st.radio("Data source",["Yahoo Finance","Synthetic demo (not market data)"],key="adv_source_"+str(ardl))
    bank=st.selectbox("Select bank",list(BANKS),format_func=lambda s:BANKS[s][0],key="adv_bank_"+str(ardl))
    years=st.selectbox("Historical horizon",[1,3,5,10],index=3 if ardl else 1,format_func=lambda v:f"{v} year(s)",key="adv_years_"+str(ardl))
    end=st.date_input("End date",value=today.date(),max_value=today.date(),key="adv_end_"+str(ardl))
    return source,bank,years,end

def ardl_page(load,today):
    st.title("ARDL modelling")
    st.caption("Autoregressive Distributed Lag · Short-run and long-run dynamics")
    with st.sidebar:
        st.subheader("ARDL configuration")
        source,bank,years,end=inputs(today,True)
        factors=st.multiselect("Explanatory factors",list(FACTORS),default=["^NSEBANK","INR=X"],format_func=lambda s:FACTORS[s])
        frequency=st.radio("Frequency",["Monthly","Daily"],horizontal=True)
        mode=st.selectbox("Lag selection",["Manual","AIC","BIC"])
        if mode=="Manual":
            p=st.slider("p — bank-price lag",1,4,1);q=st.slider("q — common distributed lag",1,4,1);maxlag=3
        else:
            maxlag=st.slider("Maximum p and q",1,4,3);p=q=1
        run=st.button("Estimate ARDL",type="primary",width="stretch")
    config=(source,bank,tuple(factors),years,str(end),frequency,mode,p,q,maxlag)
    if run: st.session_state["ardl_config"]=config
    if st.session_state.get("ardl_config")!=config:
        st.info("Select bank and macro/market factors, set the frequency and lag order, then estimate. The model uses logarithms of positive price/index levels. Default monthly sample: ten years.")
        return
    if not factors: st.error("Select at least one explanatory factor.");return
    if source.startswith("Synthetic"):st.warning("SYNTHETIC DEMO — no market-data conclusions.")
    try:
        start=pd.Timestamp(end)-pd.DateOffset(years=years)
        with st.spinner("Aligning market series and estimating ARDL…"):
            raw=load(tuple([bank,*factors]),str(start.date()),str(end),source)
            if source.startswith("Synthetic"):raw=demo_factors(raw,factors)
            d=aligned_logs(raw,bank,factors,frequency)
            r=cached_ardl(d,p,q,mode,maxlag)
    except Exception as e: st.error(f"ARDL unavailable: {e}");return
    st.subheader(f"{BANKS[bank][0]} · {frequency} log levels")
    st.caption(f"{len(d):,} common observations · {d.index[0]:%d %b %Y} – {d.index[-1]:%d %b %Y}. No forward fill; monthly uses last common observation and omits boundary months. Daily alignment treats successive common observations as model steps.")
    if r["blocked"]:
        st.warning(r["reason"]); st.dataframe(r["stationarity"],hide_index=True,width="stretch")
        st.caption("ADF classification is statistical screening, not proof. Try another factor, longer period or frequency.")
        download({"Log levels":d,"ADF screening":r["stationarity"]},f"{bank}_ARDL_screening.xlsx")
        return
    a,b,c,e=st.columns(4)
    a.metric("ARDL order",f"({r['p']}, {r['q']})");b.metric("AIC",f"{r['aic']:.2f}");c.metric("BIC",f"{r['bic']:.2f}");e.metric("Bounds F",f"{r['bounds']:.3f}" if r["bounds"] is not None else "N/A")
    t1,t2,t3,t4=st.tabs(["Model fit","Stationarity & bounds","Short & long run","Diagnostics"])
    with t1:
        plot(px.line(r["fit"][["Actual log price","Fitted log price"]],title="Actual vs in-sample fitted log price"))
        st.dataframe(r["coefficients"],width="stretch")
        if not r["lag_grid"].empty:
            st.write("Lag candidates: common hold-back sample (selection AIC/BIC)")
            st.dataframe(r["lag_grid"],hide_index=True,width="stretch")
    with t2:
        st.dataframe(r["stationarity"],hide_index=True,width="stretch")
        st.caption("ADF null is a unit root. Classification at 5%; a possible I(2) blocks inference. Bounds test uses case 3, unrestricted constant and no trend.")
        st.write(r["decision"])
        if not r["critical"].empty: st.dataframe(r["critical"],width="stretch")
    with t3:
        st.write("Unrestricted error-correction representation (UECM)")
        st.dataframe(r["ecm"],width="stretch")
        st.metric("Lagged dependent-level coefficient",f"{r['adjustment']:.4f}")
        if r["supported"]:
            st.success("Bounds above upper critical value and negative adjustment: conditional long-run estimates shown; confirm diagnostics and assumptions.")
        else: st.warning("Long-run elasticities below are algebraic estimates only; evidence does not support a stable cointegrating interpretation.")
        st.dataframe(r["longrun"],width="stretch")
        st.caption("Log-log elasticities are conditional associations, not causal estimates. Coefficients on differenced variables represent short-run effects.")
    with t4:
        plot(px.line(r["fit"]["Residual"],title="In-sample residuals"))
        st.write("Ljung–Box residual serial-correlation test")
        st.dataframe(r["diagnostics"],width="stretch")
        with st.expander("Full ARDL summary"):st.code(r["summary"],language="text")
    meta=pd.DataFrame({"Value":[source,bank,", ".join(factors),frequency,mode,r["p"],r["q"],r["aic"],r["bic"],r["bounds"],r["decision"]]},index=["Source","Bank","Factors","Frequency","Selection","p","q","AIC","BIC","Bounds F","Decision"])
    tables={"Settings":meta,"Log levels":d,"ADF":r["stationarity"],"Coefficients":r["coefficients"],"Fitted":r["fit"],"UECM":r["ecm"],"Long run":r["longrun"],"Ljung Box":r["diagnostics"]}
    if not r["critical"].empty:tables["Bounds critical"]=r["critical"]
    if not r["lag_grid"].empty:tables["Lag selection"]=r["lag_grid"]
    download(tables,f"{bank}_ARDL_analysis.xlsx")

def trading_page(load,today):
    st.title("Algorithmic trading simulator")
    st.caption("Rule-based historical trading · Long or cash · No live order execution")
    with st.sidebar:
        st.subheader("Strategy configuration")
        source,bank,years,end=inputs(today,False)
        kind=st.selectbox("Trading strategy",STRATEGIES)
        fast,slow,period,low,high,width=20,50,14,30,70,2.
        if kind in ["SMA crossover","EMA crossover"]:
            fast=st.slider("Fast lookback",2,45,20);slow=st.slider("Slow lookback",fast+1,200,max(50,fast+1))
        elif kind=="RSI":
            period=st.slider("RSI lookback",5,40,14);low=st.slider("Oversold level",10,45,30);high=st.slider("Overbought level",55,90,70)
        elif kind=="Bollinger Bands":
            period=st.slider("Band lookback",5,60,20);width=st.slider("Standard deviations",1.,3.,2.,.25)
        else:st.caption("MACD: 12 / 26 / 9 periods")
        capital=st.number_input("Initial capital (₹)",min_value=1000.,value=100000.,step=1000.)
        cost=st.number_input("Cost per buy or sell (basis points)",0.,100.,10.,1.)
        rf=st.number_input("Annual risk-free rate (%)",0.,20.,6.5,.1)
        run=st.button("Run backtest",type="primary",width="stretch")
    config=(source,bank,years,str(end),kind,fast,slow,period,low,high,width,capital,cost,rf)
    if run:st.session_state["trade_config"]=config
    if st.session_state.get("trade_config")!=config:
        st.info("Choose bank, trading rule and cost assumptions, then run a historical simulation. Signals use data through the signal date; hypothetical fills occur on the next available daily close.")
        return
    if source.startswith("Synthetic"):st.warning("SYNTHETIC DEMO — simulated market data.")
    try:
        start=pd.Timestamp(end)-pd.DateOffset(years=years)
        with st.spinner("Retrieving daily data and simulating rule-based trades…"):
            raw=load((bank,),str(start.date()),str(end),source)
            data=raw[bank].dropna()
            r=cached_trade(data,kind,fast,slow,period,low,high,width,cost/10000,capital,rf/100)
    except Exception as e:st.error(f"Backtest unavailable: {e}");return
    h=r["history"];m=r["metrics"];tr=r["trades"]
    st.subheader(f"{BANKS[bank][0]} · {kind}")
    st.caption(f"{h.index[0]:%d %b %Y} – {h.index[-1]:%d %b %Y} · Daily adjusted-close proxy · {cost:.1f} bps each side · No leverage, cash earns zero, no tax or forced final liquidation.")
    a,b,c,e=st.columns(4)
    a.metric("Net strategy return",f"{m.loc['Strategy','Total return']:.2%}")
    b.metric("Buy & hold return",f"{m.loc['Buy & hold','Total return']:.2%}")
    c.metric("Strategy Sharpe",f"{m.loc['Strategy','Sharpe']:.2f}")
    e.metric("Max drawdown",f"{m.loc['Strategy','Max drawdown']:.2%}")
    t1,t2,t3,t4=st.tabs(["Trading signals","Equity & drawdown","Trade ledger","Performance"])
    with t1:
        fig=go.Figure(go.Scatter(x=h.index,y=h["Adjusted close"],name="Adjusted close",line=dict(color="#397CEB")))
        if kind in ["SMA crossover","EMA crossover","Bollinger Bands"]:
            for col in r["indicators"]:fig.add_trace(go.Scatter(x=h.index,y=r["indicators"][col],name=col))
        for action,color,symbol in [("BUY","#16877d","triangle-up"),("SELL","#d34e52","triangle-down")]:
            v=tr[tr.Action==action];fig.add_trace(go.Scatter(x=v["Execution date"],y=v["Adjusted close"],mode="markers",name=action+" fill",marker=dict(color=color,symbol=symbol,size=12)))
        fig.update_layout(title="Historical prices, indicators and simulated fills",yaxis_title="Adjusted price (₹)");plot(fig)
        if kind in ["RSI","MACD"]:
            f=px.line(r["indicators"],title=kind+" indicator")
            if kind=="RSI":
                f.add_hline(y=low,line_dash="dash");f.add_hline(y=high,line_dash="dash")
            plot(f)
    with t2:
        plot(px.line(h[["Strategy equity","Buy & hold equity"]],title="Growth of initial capital",labels={"value":"Equity (₹)"}))
        plot(px.line(h[["Strategy drawdown","Buy & hold drawdown"]],title="Drawdown from previous peak").update_yaxes(tickformat=".0%"))
    with t3:
        x,y,z=st.columns(3);x.metric("Execution events",len(tr));y.metric("Closed round trips",r["closed"]);z.metric("Closed trade win rate",f"{r['win_rate']:.1%}" if np.isfinite(r["win_rate"]) else "N/A")
        st.dataframe(tr.style.format({"Closed trade net return":"{:.2%}"},na_rep="—"),width="stretch",hide_index=True)
        st.caption("Open trades remain marked to market; win rate includes only completed round trips and both transaction costs.")
    with t4:
        st.dataframe(m.style.format({c:"{:.2f}" if c in ["Sharpe","Sortino","Beta","Information ratio","Treynor"] else "{:.2%}" for c in m.columns},na_rep="—"),width="stretch")
        st.caption("Historical performance only; parameter choices are not independently validated. Costs are simplified; adjusted closes are not guaranteed executable prices.")
    meta=pd.DataFrame({"Value":[source,bank,kind,fast,slow,period,low,high,width,capital,cost,rf]},index=["Source","Bank","Strategy","Fast","Slow","Period","Lower RSI","Upper RSI","Band width","Capital INR","Cost bps per side","Assumed annual RF %"])
    download({"Settings":meta,"Daily ledger":h,"Indicators":r["indicators"],"Trade executions":tr,"Performance":m},f"{bank}_trading_backtest.xlsx")
