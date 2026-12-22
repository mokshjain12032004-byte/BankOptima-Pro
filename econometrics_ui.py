import io
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from engine import BANKS
from econometrics import mean_model,volatility_model
from design import PALETTE

@st.cache_data(max_entries=32,show_spinner=False)
def fit_mean(prices,kind,p,d,q,h):
    return mean_model(prices,kind,p,d,q,h)
@st.cache_data(max_entries=32,show_spinner=False)
def fit_vol(prices,kind,p,q,h):
    return volatility_model(prices,kind,p,q,h)

def plot(fig):
    fig.update_layout(colorway=PALETTE,margin=dict(l=15,r=15,t=48,b=20),hovermode="x unified",legend_title_text="")
    st.plotly_chart(fig,width="stretch")

def download(tables,name):
    b=io.BytesIO()
    with pd.ExcelWriter(b,engine="xlsxwriter",engine_kwargs={"options":{"strings_to_formulas":False}}) as w:
        for key,df in tables.items():
            df.to_excel(w,sheet_name=key[:31])
            w.sheets[key[:31]].freeze_panes(1,1)
            w.sheets[key[:31]].set_column(0,len(df.columns),22)
    st.download_button("Download model workbook",b.getvalue(),file_name=name,mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

def render(page,load,today):
    is_mean=page=="ARMA & ARIMA"
    st.title("Time-series forecasting" if is_mean else "Conditional volatility lab")
    st.caption("ARMA / ARIMA · Mean dynamics" if is_mean else "ARCH / GARCH · Risk dynamics")
    with st.sidebar:
        st.subheader("Model configuration")
        source=st.radio("Econometric data source",["Yahoo Finance","Synthetic demo (not market data)"])
        ticker=st.selectbox("Select bank",list(BANKS),format_func=lambda s:BANKS[s][0])
        years=st.selectbox("Historical horizon",[1,3,5,10],index=1,format_func=lambda v:f"{v} year(s)")
        end=st.date_input("Analysis end date",value=today.date(),max_value=today.date())
        kind=st.selectbox("Model",["ARMA","ARIMA"] if is_mean else ["ARCH","GARCH"])
        p=st.slider("p — autoregressive / ARCH lags",0 if is_mean else 1,5,1)
        d=st.slider("d — differencing order",0,2,1) if kind=="ARIMA" else 0
        q=st.slider("q — moving-average / GARCH lags",0 if is_mean else 1,5,1) if kind!="ARCH" else 0
        h=st.selectbox("Forecast observations",[5,10,20,30,60],index=2)
        run=st.button("Fit model & forecast",type="primary",width="stretch")
    config=(page,source,ticker,years,str(end),kind,p,d,q,h)
    if run: st.session_state["lab_run"]=config
    if st.session_state.get("lab_run")!=config:
        st.info("Choose a bank and model, then click Fit model & forecast. ARMA models log returns; ARIMA models adjusted prices; ARCH and GARCH estimate conditional volatility of log returns.")
        return
    if source.startswith("Synthetic"): st.warning("SYNTHETIC DEMO — simulated observations, not actual market prices.")
    start=pd.Timestamp(end)-pd.DateOffset(years=years)
    with st.spinner("Retrieving data and estimating model…"):
        try:
            raw=load((ticker,),str(start.date()),str(end),source)
            prices=raw[ticker].dropna()
            if len(prices)<120: raise ValueError("Insufficient historical prices. Try a longer horizon or rerun after the data-provider restriction clears.")
            result=fit_mean(prices,kind,p,d,q,h) if is_mean else fit_vol(prices,kind,p,q,h)
        except Exception as e:
            st.error(f"Model unavailable: {e}");return
    st.subheader(f"{BANKS[ticker][0]} · {kind}")
    st.caption(f"{len(prices):,} valid prices · {prices.index[0]:%d %b %Y} – {prices.index[-1]:%d %b %Y} · Future horizon in trading observations, not calendar dates")
    if (prices.index[0]-start).days>10: st.warning("The available history starts later than requested; model uses the actual displayed observation range.")
    if not result["converged"]: st.warning("At least one fit did not converge. Treat results with caution; try a simpler order.")
    meta=pd.DataFrame({"Value":[source,ticker,kind,p,d,q,h,str(prices.index[0].date()),str(prices.index[-1].date())]},index=["Data source","Ticker","Model","p","d","q","Forecast observations","Effective price start","Effective price end"])
    if is_mean:
        a,b,c,e=st.columns(4)
        a.metric("AIC",f'{result["aic"]:,.2f}');b.metric("BIC",f'{result["bic"]:,.2f}')
        c.metric("Holdout RMSE",f'{result["evaluation"]["RMSE"]:.3f}');e.metric("Holdout MAE",f'{result["evaluation"]["MAE"]:.3f}')
        unit="Daily log return (%)" if kind=="ARMA" else "Adjusted price (₹)"
        st.caption(f"Model order {result['order']} · units: {unit}. AIC/BIC apply to the full-sample fit; predictive metrics use a fixed 80/20 chronological training/holdout split.")
        t1,t2,t3,t4=st.tabs(["Forecast","Stationarity & ACF/PACF","Validation","Model diagnostics"])
        with t1:
            hist=result["input"].tail(100); future=result["forecast"]
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=np.arange(-len(hist)+1,1),y=hist,mode="lines",name="Observed",line=dict(color=PALETTE[1])))
            fig.add_trace(go.Scatter(x=future.index,y=future["Upper 95%"],line=dict(width=0),showlegend=False,hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=future.index,y=future["Lower 95%"],fill="tonexty",fillcolor="rgba(39,199,173,.20)",line=dict(width=0),name="95% prediction interval"))
            fig.add_trace(go.Scatter(x=future.index,y=future["Forecast"],mode="lines+markers",line=dict(color=PALETTE[0],dash="dash"),name="Forecast"))
            fig.add_vline(x=0,line_dash="dot");fig.update_layout(title="Observed series and future forecast",xaxis_title="Observation relative to last historical value",yaxis_title=unit)
            plot(fig);st.dataframe(future,width="stretch")
        with t2:
            st.dataframe(result["adf"],hide_index=True,width="stretch")
            st.caption("ADF null: unit root. A failure to reject the null is not proof of nonstationarity; rejection is evidence against a unit root.")
            corr=result["correlation"]; fig=make_subplots(rows=1,cols=2,subplot_titles=["ACF","PACF"])
            for i,col in enumerate(["ACF","PACF"],1): fig.add_trace(go.Bar(x=corr.Lag,y=corr[col],name=col,marker_color=PALETTE[i-1]),row=1,col=i)
            fig.update_layout(title="Model-input correlograms",showlegend=False);plot(fig)
        with t3:
            st.caption("Fixed-origin multi-step holdout prediction, fitted only on the first 80%. Naive baseline is zero log return for ARMA, or last training price for ARIMA.")
            fig=px.line(result["test"],title="Actual vs predicted on unseen observations",labels={"value":unit,"index":"Date","variable":"Series"});plot(fig)
            st.dataframe(pd.DataFrame(result["evaluation"],index=["Holdout metrics"]),width="stretch")
        with t4:
            st.dataframe(result["params"],width="stretch");st.dataframe(result["ljungbox"],width="stretch")
            plot(px.line(result["residual"],title="Model residuals"))
            with st.expander("Full model summary"): st.code(result["summary"],language="text")
        download({"Settings":meta,"Prices":prices.to_frame("Adjusted close"),"Forecast":result["forecast"],"Holdout":result["test"],"Evaluation":pd.DataFrame(result["evaluation"],index=["Holdout"]),"ADF":result["adf"],"ACF PACF":result["correlation"],"Coefficients":result["params"],"Residuals":result["residual"].to_frame(),"Ljung Box":result["ljungbox"],"Fit":pd.DataFrame({"AIC":[result["aic"]],"BIC":[result["bic"]],"Converged":[result["converged"]]})},f"{ticker}_{kind}_analysis.xlsx")
    else:
        a,b,c,e=st.columns(4)
        a.metric("AIC",f'{result["aic"]:,.2f}');b.metric("BIC",f'{result["bic"]:,.2f}')
        c.metric("Persistence",f'{result["persistence"]:.4f}')
        e.metric("Next observation volatility",f'{result["forecast"].iloc[0,1]:.2f}%')
        st.caption("Returns: 100 × log price change. Conditional volatility and its forecasts are daily percentage volatility, not annualized volatility or predicted returns.")
        if result["persistence"]>=1: st.warning("Estimated persistence is at least one; a finite stationary unconditional variance is not supported.")
        t1,t2,t3=st.tabs(["Volatility & forecast","ARCH-LM diagnostics","Model coefficients"])
        with t1:
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=result["returns"].index,y=result["returns"],name="Log returns (%)",line=dict(width=.8,color=PALETTE[1]),opacity=.5))
            fig.add_trace(go.Scatter(x=result["volatility"].index,y=result["volatility"],name="Conditional daily volatility (%)",line=dict(color=PALETTE[2],width=2)))
            fig.update_layout(title="Volatility clustering and conditional volatility",yaxis_title="Daily %");plot(fig)
            f=result["forecast"]
            fig=px.line(f,y="Forecast daily volatility (%)",markers=True,title="Future conditional volatility",labels={"value":"Daily volatility (%)"});plot(fig)
            st.dataframe(f,width="stretch")
        with t2:
            st.caption("ARCH-LM null: no ARCH effects at the tested lags. Post-fit residual test checks remaining volatility structure.")
            st.dataframe(result["arch_lm"],width="stretch")
            st.write("Ljung–Box test on squared standardized residuals")
            st.dataframe(result["ljungbox"],width="stretch")
            plot(px.line(result["residual"],title="Standardized residuals"))
        with t3:
            st.dataframe(result["params"],width="stretch")
            with st.expander("Full model summary"): st.code(result["summary"],language="text")
        download({"Settings":meta,"Prices":prices.to_frame("Adjusted close"),"Returns":result["returns"].to_frame("Log returns (%)"),"Conditional volatility":result["volatility"].to_frame(),"Forecast":result["forecast"],"ARCH LM":result["arch_lm"],"Coefficients":result["params"],"Ljung Box":result["ljungbox"],"Model fit":pd.DataFrame({"AIC":[result["aic"]],"BIC":[result["bic"]],"Persistence":[result["persistence"]],"Converged":[result["converged"]]})},f"{ticker}_{kind}_analysis.xlsx")
    st.caption("Historical model estimates and statistical forecasts are educational and uncertain; they are not investment recommendations.")
