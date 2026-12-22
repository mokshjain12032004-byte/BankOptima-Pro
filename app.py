"""BankOptima Pro | MBA Finance classroom project, Moksh Jain.
Inspired by FINA Template (JOS-RE/fin-app-tutorial); independent implementation.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import io
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from engine import *

from design import apply,home,PALETTE
from econometrics_ui import render
from advanced_ui import ardl_page,trading_page
st.set_page_config(page_title="BankOptima Pro",page_icon="📊",layout="wide")
apply()
today=pd.Timestamp(datetime.now(ZoneInfo("Asia/Kolkata")).date())-pd.Timedelta(days=1)
models=["Maximum Sharpe","Minimum variance","Equal weight","Maximum return","Target return"]
@st.cache_data(ttl=3600,show_spinner=False)
def load(symbols,start,end,mode):
    if mode.startswith("Synthetic"):
        return demo_prices(list(symbols),start,end)
    raw=yf.download(list(symbols),start=str(start),end=str(pd.Timestamp(end)+pd.Timedelta(days=1))[:10],
                    auto_adjust=True,interval="1d",threads=4,progress=False,timeout=15)
    prices=extract_close(raw,list(symbols))
    missing=[s for s in symbols if s not in prices or prices[s].notna().sum()==0]
    # One bounded retry on missing symbols; never substitute simulated prices.
    if missing:
        time.sleep(2)
        try:
            retry=yf.download(missing,start=str(start),end=str(pd.Timestamp(end)+pd.Timedelta(days=1))[:10],
                              auto_adjust=True,interval="1d",threads=False,progress=False,timeout=12)
            recovered=extract_close(retry,missing)
            prices=prices.combine_first(recovered)
        except Exception:
            pass
    return clean(prices.reindex(columns=symbols))

with st.sidebar:
    st.markdown("## BankOptima Pro")
    st.caption("Financial analytics · NMIMS Bengaluru | V3.0")
    page=st.radio("Navigation",["Home","Portfolio intelligence","ARMA & ARIMA","ARCH & GARCH","ARDL modelling","Algorithmic trading"],key="nav")
if page=="Home":
    home()
    st.stop()
if page=="ARDL modelling":
    ardl_page(load,today)
    st.stop()
if page=="Algorithmic trading":
    trading_page(load,today)
    st.stop()
if page!="Portfolio intelligence":
    render(page,load,today)
    st.stop()
st.title("Portfolio intelligence")
st.caption("BankOptima Pro · Banking portfolio optimization & risk analytics")
with st.sidebar:
    st.header("Configure analysis")
    mode=st.radio("Data source",["Yahoo Finance","Synthetic demo (not market data)"])
    universe=st.selectbox("Bank universe",["Original four banks","All 25 banks","PSU","Private","SFB","Custom"])
    preset={"Original four banks":list(BANKS)[:4],"All 25 banks":list(BANKS),"Custom":[]}
    default=preset.get(universe,[s for s,v in BANKS.items() if v[1]==universe])
    symbols=st.multiselect("Select banks",list(BANKS),default=default,format_func=lambda s:f"{BANKS[s][0]} · {s[:-3]}",key="selection_"+universe)
    horizon=st.selectbox("Historical horizon",["1 year","3 years","5 years","10 years","Custom"],index=0)
    end=st.date_input("End date (last completed day)",value=today.date(),max_value=today.date())
    auto_start=(pd.Timestamp(end)-pd.DateOffset(years=int(horizon.split()[0]) if horizon!="Custom" else 1)).date()
    start=st.date_input("Start date",value=auto_start,max_value=end,key="start_"+horizon+"_"+str(end),disabled=horizon!="Custom")
    strict=st.checkbox("Require full horizon per bank",value=True,help="Exclude incomplete, stale or sparse histories. Uncheck to permit shorter common history.")
    rf=st.number_input("Annual risk-free rate (%)",0.,20.,6.5,.1)/100
    cap=st.slider("Maximum weight per bank (%)",5,100,100,5)/100
    amount=st.number_input("Illustrative investment (₹)",min_value=1000,value=100000,step=1000)
    model=st.selectbox("Optimization strategy",models)
    target=st.number_input("Target annual mean return (%)",-100.,300.,15.,1.)/100 if model=="Target return" else None
    run=st.button("Run analysis",type="primary",width="stretch")
    st.caption("NMIMS Bengaluru · Financial Analytics · Educational use only")
    if st.button("Clear market-data cache"):
        st.cache_data.clear()

@st.cache_data(show_spinner=False,max_entries=12)
def calculations(returns,rf,cap,model,target):
    chosen=solve(returns,model,rf,cap,target)
    weights={m:solve(returns,m,rf,cap) for m in models[:4]}
    weights[model]=chosen
    return weights,frontier(returns,rf,cap),random_cloud(returns,rf,cap)

def line(data,title,y):
    fig=px.line(data,title=title,labels={"value":y,"index":"Date","variable":"Series"})
    fig.update_layout(colorway=PALETTE,hovermode="x unified",legend_title_text="",margin=dict(l=5,r=5,t=50,b=5))
    st.plotly_chart(fig,width="stretch")

def pct_table(df):
    cols=[c for c in df.columns if c not in ["Sharpe","Sortino","Beta","Information ratio","Treynor"]]
    return df.style.format({**{c:"{:.2%}" for c in cols},**{c:"{:.2f}" for c in df.columns if c not in cols}},na_rep="—")

def excel(tables):
    b=io.BytesIO()
    with pd.ExcelWriter(b,engine="xlsxwriter",datetime_format="yyyy-mm-dd",engine_kwargs={"options":{"strings_to_formulas":False,"strings_to_urls":False}}) as writer:
        for name,df in tables.items():
            df.to_excel(writer,sheet_name=name[:31])
            ws=writer.sheets[name[:31]]
            ws.freeze_panes(1,1);ws.set_column(0,0,25);ws.set_column(1,max(1,len(df.columns)),20)
    return b.getvalue()

config=(tuple(symbols),str(start),str(end),mode,strict,rf,cap,amount,model,target)
if run:
    st.session_state["config"]=config
if st.session_state.get("config")!=config:
    st.info("Choose banks and settings in the sidebar, then select Run analysis. Start with the original four banks or try all 25.")
    st.markdown("### Explore the bank universe")
    st.dataframe(pd.DataFrame([(s,*v) for s,v in BANKS.items()],columns=["Yahoo symbol","Bank","Group"]),hide_index=True,width="stretch")
    st.stop()
if len(symbols)<2 or start>=end:
    st.error("Select at least two banks and a valid date range.");st.stop()
if mode.startswith("Synthetic"):
    st.warning("SYNTHETIC DEMO — simulated data, not actual stock prices or investment results.")
else:
    st.caption("Yahoo Finance adjusted daily closing prices. Not an exchange live-tick feed; prices may be delayed.")
with st.spinner("Downloading and validating selected bank histories…"):
    try:
        raw=load(tuple(symbols+[BENCH]),str(start),str(end),mode)
        p,r,coverage=prepare(raw,symbols,start,end,strict)
    except Exception as e:
        st.error(f"Data request failed: {e}. Retry later or choose explicitly labelled synthetic demo.")
        st.stop()
excluded=coverage.index[~coverage.Included].tolist()
if excluded: st.warning("Excluded for missing, incomplete, or stale data (possible provider limit): "+", ".join(excluded))
with st.expander("Data availability and validation",expanded=bool(excluded)):
    st.dataframe(coverage,width="stretch")
if len(r)<60 or len(r.columns)<2:
    st.error("Not enough aligned historical returns. Change the selection, shorten the period, or explicitly allow shorter histories. Do not interpret missing data as zero returns.");st.stop()
if len(r.columns)*cap<1-1e-9:
    st.error(f"Weight cap infeasible for {len(r.columns)} eligible banks. Increase the cap.");st.stop()
if (r.index[0]-pd.Timestamp(start)).days>12:
    st.warning("Effective common return history starts later than the requested period.")
st.caption(f"Effective sample: {r.index[0]:%d %b %Y} – {r.index[-1]:%d %b %Y} · {len(r):,} aligned daily returns · {len(r.columns)} eligible banks")
bench=raw.reindex(columns=[BENCH])[BENCH].pct_change(fill_method=None).reindex(r.index)
if bench.notna().sum()<60:
    bench=None;st.warning("Nifty Bank benchmark unavailable or too sparse. Benchmark analytics omitted. Clear market-data cache and retry later if needed.")
else:
    st.caption("Nifty Bank is a price index proxy, not a total-return index; stock returns include Yahoo adjustments.")
with st.spinner("Optimizing weights and calculating efficient frontier…"):
    try: weights,front,cloud=calculations(r,rf,cap,model,target)
    except ValueError as e:
        st.error(str(e));st.stop()
w=weights[model]
port=r@w; perf=pd.DataFrame({m:r@v for m,v in weights.items()})
metrics=pd.DataFrame({m:stats(perf[m],rf,bench) for m in perf}).T
allocation=pd.DataFrame(weights,index=r.columns)
allocation["Bank"]=[BANKS[s][0] for s in r.columns]
allocation["Illustrative INR"]=w*amount
chosen=metrics.loc[model]
a,b,c,d=st.columns(4)
a.metric("Expected annual mean",f"{chosen['Annualized mean return']:.2%}")
b.metric("Annualized volatility",f"{chosen['Annualized volatility']:.2%}")
c.metric("Sharpe ratio",f"{chosen['Sharpe']:.2f}")
d.metric("Historical max drawdown",f"{chosen['Max drawdown']:.2%}")
st.caption("Estimates from the same historical sample; not forecasts or recommendations. Long-only, fully invested portfolios; constant target weights rebalanced daily, unless noted.")
tabs=st.tabs(["Overview","Optimization","Risk analytics","Backtesting","1Y vs 5Y","Data & export"])
tables={"Coverage":coverage,"Adjusted prices":p,"Aligned daily returns":r,"Weights":allocation,"Portfolio metrics":metrics,"Portfolio returns":perf,"Efficient frontier":front}
with tabs[0]:
    st.subheader("Stock performance")
    normalized=p.apply(lambda s:s/s.dropna().iloc[0]*100)
    price_view=st.radio("Price chart",["Rebased to 100","Adjusted closing price (₹)"],horizontal=True)
    if price_view=="Rebased to 100": line(normalized,"Adjusted prices rebased to 100","Index")
    else: line(p,"Adjusted closing price history","INR")
    screener=pd.DataFrame({s:stats(r[s],rf,bench) for s in r}).T
    screener.insert(0,"Bank",[BANKS[s][0] for s in screener.index]);screener.insert(1,"Group",[BANKS[s][1] for s in screener.index])
    st.dataframe(screener.style.format({c:"{:.2%}" for c in screener.select_dtypes("number").columns if c not in ["Sharpe","Sortino","Beta","Information ratio","Treynor"]}).format({c:"{:.2f}" for c in ["Sharpe","Sortino","Beta","Information ratio","Treynor"] if c in screener}),width="stretch")
    tables["Stock metrics"]=screener
    series=perf[[model,"Equal weight"]].loc[:,lambda x:~x.columns.duplicated()]
    if bench is not None: series=series.join(bench.rename("Nifty Bank")).dropna()
    line((1+series).cumprod()*100,"Historical portfolio comparison (in-sample)","Value index")
    st.dataframe(pct_table(metrics),width="stretch")
with tabs[1]:
    st.subheader("Efficient frontier")
    fig=px.scatter(cloud,x="Risk",y="Return",color="Sharpe",opacity=.45,color_continuous_scale="Tealgrn")
    if not front.empty: fig.add_trace(go.Scatter(x=front.Risk,y=front.Return,mode="lines",name="Efficient frontier",line=dict(color="#f2a900",width=3)))
    mu,cov=moments(r)
    for name,v in weights.items():
        fig.add_trace(go.Scatter(x=[np.sqrt(max(v@cov@v,0))],y=[v@mu],mode="markers",name=name,marker=dict(size=13,symbol="diamond")))
    tang=weights["Maximum Sharpe"];tvol=np.sqrt(tang@cov@tang)
    if tvol>0:
        xx=np.linspace(0,tvol,30);fig.add_trace(go.Scatter(x=xx,y=rf+xx*(tang@mu-rf)/tvol,mode="lines",name="CAL (cash to tangency)",line=dict(dash="dash")))
    fig.update_layout(xaxis_tickformat=".0%",yaxis_tickformat=".0%",xaxis_title="Annualized volatility",yaxis_title="Expected annual mean return")
    st.plotly_chart(fig,width="stretch")
    st.subheader("Portfolio allocation")
    alloc_view=allocation.loc[allocation[model]>1e-7].reset_index()
    left,right=st.columns([1,1])
    with left:
        donut=px.pie(alloc_view,names="Bank",values=model,hole=.55,color_discrete_sequence=PALETTE,title="Optimized weight allocation")
        donut.update_traces(textposition="inside",textinfo="percent")
        st.plotly_chart(donut,width="stretch")
    with right:
        by_group=pd.DataFrame({"Group":[BANKS[s][1] for s in allocation.index],"Weight":allocation[model].values}).groupby("Group",as_index=False).sum()
        group_fig=px.pie(by_group,names="Group",values="Weight",hole=.55,color_discrete_sequence=PALETTE,title="Bank category allocation")
        group_fig.update_traces(textinfo="percent+label")
        st.plotly_chart(group_fig,width="stretch")
    st.plotly_chart(px.bar(allocation.reset_index(),x="Bank",y=model,color="Bank",labels={model:"Weight"}).update_layout(yaxis_tickformat=".0%",showlegend=False),width="stretch")
    st.dataframe(allocation.style.format({**{m:"{:.2%}" for m in weights},"Illustrative INR":"₹{:,.2f}"}),width="stretch")
with tabs[2]:
    st.subheader("Correlation matrix")
    corr=r.corr();cov=r.cov()*N
    st.plotly_chart(px.imshow(corr,zmin=-1,zmax=1,color_continuous_scale="RdBu_r",text_auto=".2f",aspect="auto"),width="stretch")
    st.subheader("Annualized covariance matrix")
    st.dataframe(cov.style.format("{:.4f}"),width="stretch")
    wealth=(1+perf).cumprod()
    line(wealth/wealth.cummax().clip(lower=1)-1,"Drawdown from historical peak","Drawdown")
    st.dataframe(pct_table(metrics),width="stretch")
    tables["Correlation"]=corr;tables["Annual covariance"]=cov
with tabs[3]:
    st.subheader("Chronological out-of-sample test")
    st.caption("First 70% of aligned observations fit the weights; last 30% are evaluated with those frozen target weights, daily rebalancing and no fees. Selection of today's listed banks creates survivorship bias.")
    if model=="Target return":
        st.info("Choose a non-target-return strategy to run the held-out backtest.")
    else:
        try:
            bw,bp,be,split=backtest(r,model,rf,cap)
            bt=pd.DataFrame({model:bp,"Equal-weight benchmark":be})
            if bench is not None: bt=bt.join(bench.rename("Nifty Bank")).dropna()
            st.write(f"First test return: {split:%d %b %Y} · {len(bp)} held-out observations")
            line((1+bt).cumprod()*100,"Held-out performance","Value index")
            bm=pd.DataFrame({m:stats(bt[m],rf) for m in bt}).T
            st.dataframe(pct_table(bm),width="stretch")
            tables["Backtest returns"]=bt;tables["Backtest metrics"]=bm;tables["Training weights"]=pd.DataFrame({"Weight":bw},index=r.columns)
        except ValueError as e: st.info(str(e))
with tabs[4]:
    st.subheader("Short-run vs long-run optimization")
    st.caption("Uses the same end date and identical eligible bank universe for both periods. Separate data retrieval is triggered below.")
    compare_key=("compare",tuple(symbols),str(end),mode,rf,cap)
    if st.button("Calculate 1-year vs 5-year"): st.session_state["compare_key"]=compare_key
    if st.session_state.get("compare_key")==compare_key:
        try:
            s5=pd.Timestamp(end)-pd.DateOffset(years=5);s1=pd.Timestamp(end)-pd.DateOffset(years=1)
            raw5=load(tuple(symbols+[BENCH]),str(s5.date()),str(end),mode)
            _,r5,c5=prepare(raw5,symbols,s5,end,True)
            eligible=r5.columns.tolist()
            _,r1,c1=prepare(raw5,eligible,s1,end,True)
            common=r1.columns.tolist()
            # Realign 5-year returns to common set.
            _,r5,_=prepare(raw5,common,s5,end,True)
            if len(common)<2 or len(r1)<60 or len(r5)<60: raise ValueError("Fewer than two banks have both complete horizons.")
            if len(common)*cap<1-1e-9: raise ValueError("Weight cap infeasible for common bank universe.")
            rows={}; ww={}
            for label,rr in [("1 year",r1),("5 years",r5)]:
                for m in ["Maximum Sharpe","Minimum variance","Equal weight"]:
                    vv=solve(rr,m,rf,cap);key=label+" · "+m
                    rows[key]=stats(rr@vv,rf);ww[key]=pd.Series(vv,index=rr.columns)
            cmp=pd.DataFrame(rows).T;cw=pd.DataFrame(ww)
            st.write("Common eligible banks: "+", ".join(common))
            st.dataframe(pct_table(cmp),width="stretch")
            st.dataframe(cw.style.format("{:.2%}"),width="stretch")
            st.plotly_chart(px.bar(cw[["1 year · Maximum Sharpe","5 years · Maximum Sharpe"]],barmode="group",title="Max Sharpe allocation by horizon").update_layout(yaxis_tickformat=".0%"),width="stretch")
            tables["Horizon metrics"]=cmp;tables["Horizon weights"]=cw;tables["5Y coverage"]=c5
        except Exception as e: st.warning(f"Comparison unavailable: {e}")
with tabs[5]:
    st.subheader("Download research workbook")
    st.dataframe(p.tail(20),width="stretch")
    tables["Settings"]=pd.DataFrame({"Value":[mode,str(start),str(end),str(r.index[0].date()),str(r.index[-1].date()),rf,cap,amount,model,str(strict),"252","Long-only; daily target-weight rebalancing; no costs; Nifty Bank price index proxy"]},index=["Data source","Requested start","Requested end","Effective start","Effective end","Risk-free rate","Maximum weight","Illustrative INR","Strategy","Full horizon required","Annualization","Assumptions"])
    if bench is not None: tables["Benchmark returns"]=bench.to_frame()
    st.download_button("Download Excel workbook",excel(tables),file_name="BankOptima_Pro_Analysis.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download adjusted prices CSV",p.to_csv(),"BankOptima_prices.csv","text/csv")
    with st.expander("Methodology & attribution"):
        st.markdown("""- Mean return = daily arithmetic mean × 252; volatility = daily standard deviation × √252.
- CAGR = compounded wealth raised to 252 / observations; Sharpe uses annual arithmetic return less annual assumed risk-free rate.
- Sortino uses downside deviation relative to daily risk-free rate; historical VaR and CVaR are one-day losses at 95% confidence.
- SLSQP solves constrained mean-variance models; maximum return uses linear programming. Max Sharpe uses multiple starts, not a guarantee of global optimality.
- Missing prices are not filled. Historical returns require consecutive observed prices, and incomplete common rows are dropped.
- The original FINA teaching template is credited to [JOS-RE/fin-app-tutorial](https://github.com/JOS-RE/fin-app-tutorial) by Joshith Gopidi (MIT License, 2026). This separate app is an independently written extension for the NMIMS Bengaluru Financial Analytics project team. Original repository LICENSE and README remain untouched.
- Historical educational simulation; not financial advice.""")
