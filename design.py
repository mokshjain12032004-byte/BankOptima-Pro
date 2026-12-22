"""Visual styling and academic introduction."""
from pathlib import Path
import streamlit as st
from team import MEMBERS,FACULTY

PALETTE=["#27C7AD","#5C91F0","#F6BE56","#A78BFA","#FB7185","#59B8E8","#88C76A","#E98C4B"]
CSS="""
<style>
/* Explicit foreground/background pairs for custom cards. Native Streamlit widgets keep their own theme. */
:root {
  --bo-teal:#26cdb5; --bo-blue:#5479f5; --bo-gold:#f4be67;
  --bo-edge:#bfd4dd;
  --bo-panel:#ffffff; --bo-ink:#172c44; --bo-muted:#415b6d;
}
.block-container{padding-top:2.5rem;max-width:1480px;padding-bottom:3rem}
/* Animated, low-contrast financial-terminal grid and aurora. No overlay on controls. */
[data-testid="stAppViewContainer"] {
  background-image:
    radial-gradient(ellipse at 12% 20%,rgba(35,185,169,.20) 0%,transparent 43%),
    radial-gradient(ellipse at 84% 12%,rgba(84,121,245,.22) 0%,transparent 45%),
    radial-gradient(ellipse at 70% 95%,rgba(244,190,103,.11) 0%,transparent 42%),
    linear-gradient(90deg,rgba(126,155,182,.075) 1px,transparent 1px),
    linear-gradient(rgba(126,155,182,.075) 1px,transparent 1px);
  background-size:145% 145%,150% 150%,140% 140%,42px 42px,42px 42px;
  animation:boAurora 24s ease-in-out infinite;
}
@keyframes boAurora {
  0%,100% {background-position:0% 0%,100% 0%,100% 100%,0 0,0 0}
  50% {background-position:60% 45%,35% 60%,20% 60%,21px 21px,21px 21px}
}
/* Keep Streamlit toolbar and its navigation icons in their native theme. */
[data-testid="stSidebar"] {
  background-image:linear-gradient(160deg,rgba(36,157,159,.13),transparent 42%,rgba(84,121,245,.09));
  border-right:1px solid var(--bo-edge);
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {letter-spacing:-.7px}
[data-testid="stSidebar"] [role="radiogroup"] label {
  border-radius:9px;padding:3px 7px;transition:background .2s,transform .2s;
}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {background:rgba(38,205,181,.10);transform:translateX(2px)}
/* Global metrics/chart cards. Keep chart axes, controls and table contents native. */
[data-testid="stMetric"],[data-testid="stPlotlyChart"],[data-testid="stDataFrame"],[data-testid="stExpander"] {
  border:1px solid var(--bo-edge);
  border-radius:16px;
  box-shadow:0 7px 22px rgba(5,20,35,.08);
}
[data-testid="stMetric"]{
  padding:18px 20px;
  background:#ffffff !important;
  color:#172c44 !important;
  border-top:3px solid #16877d;
  transition:transform .2s,border-color .2s,box-shadow .2s;
  animation:boReveal .55s ease both;
}
[data-testid="stMetric"]:hover{transform:translateY(-4px);border-color:var(--bo-teal);box-shadow:0 9px 26px rgba(38,205,181,.15)}
[data-testid="stMetric"] [data-testid="stMetricLabel"],
[data-testid="stMetric"] [data-testid="stMetricLabel"] *{color:#415b6d !important;opacity:1 !important}
[data-testid="stMetric"] [data-testid="stMetricValue"],
[data-testid="stMetric"] [data-testid="stMetricValue"] *{color:#172c44 !important;opacity:1 !important;font-weight:750;letter-spacing:-.55px}
[data-testid="stPlotlyChart"]{padding:5px 5px 3px;transition:border-color .25s;animation:boReveal .45s ease both}
[data-testid="stPlotlyChart"]:hover{border-color:rgba(38,205,181,.55)}
[data-testid="stDataFrame"]{border-radius:10px}
[data-testid="stTabs"] button{font-weight:650;border-radius:8px 8px 0 0;transition:background .18s}
[data-testid="stTabs"] button:hover{background:rgba(38,205,181,.09)}
[data-testid="stTabs"] button[aria-selected="true"]{background:rgba(38,205,181,.12)}
.stButton button,.stDownloadButton button{
  border-radius:11px;transition:transform .2s,box-shadow .2s,border-color .2s;
}
.stButton button:hover,.stDownloadButton button:hover{transform:translateY(-2px);border-color:var(--bo-teal);box-shadow:0 6px 22px rgba(38,205,181,.18)}
.stButton button[kind="primary"]{background:linear-gradient(112deg,#137e89,#145b87);color:#fff;border:1px solid #2ba99e;font-weight:650}
[data-testid="stImage"] img{border-radius:12px;background:#fff;padding:5px;box-shadow:0 6px 22px #081a2c22}
/* Homepage: moving aurora, grid in the hero only, and a quiet sheen. */
.hero {
  position:relative;isolation:isolate;overflow:hidden;
  border:1px solid #3b8199;border-radius:25px;
  background:linear-gradient(120deg,#071b32 8%,#103c56 42%,#106764 68%,#112b50);
  background-size:220% 220%;
  padding:clamp(30px,4.5vw,62px);color:#edf7ff;
  box-shadow:0 16px 50px rgba(5,25,44,.26);
  animation:boHero 13s ease-in-out infinite,boReveal .6s ease both;
}
.hero:before {
  content:"";position:absolute;inset:0;z-index:-1;pointer-events:none;
  background-image:linear-gradient(rgba(131,223,229,.10) 1px,transparent 1px),linear-gradient(90deg,rgba(131,223,229,.10) 1px,transparent 1px);
  background-size:32px 32px;
  mask-image:linear-gradient(90deg,transparent,#000);
  animation:boGrid 16s linear infinite;
}
.hero:after {
  content:"";position:absolute;width:55%;height:160%;right:-18%;top:-50%;
  z-index:-1;pointer-events:none;border-radius:50%;background:radial-gradient(ellipse,rgba(89,239,210,.34),transparent 65%);
  animation:boGlow 9s ease-in-out infinite;
}
.hero h1{font-size:clamp(34px,5.5vw,66px);line-height:1.06;letter-spacing:-2px;color:#fff;margin:12px 0;text-shadow:0 6px 26px #001a3160}
.hero p{font-size:17px;line-height:1.55;color:#d7edf3;max-width:850px;margin:12px 0 0}
.hero .eyebrow{color:#80f4d8;font-size:11px;font-weight:800;letter-spacing:2px}
.faculty{
  margin:20px 0;border:1px solid rgba(244,190,103,.35);border-left:4px solid var(--bo-gold);
  padding:22px 24px;background:linear-gradient(105deg,#fff5df,#ffffff);color:#172c44 !important;
  border-radius:15px;box-shadow:0 6px 24px rgba(76,56,24,.06)
}
.faculty strong{font-size:23px;color:#172c44 !important}
.teamgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:10px 0 24px}
.member{
  position:relative;overflow:hidden;
  padding:18px 19px;border:1px solid var(--bo-edge);
  border-radius:13px;font-weight:650;
  background:linear-gradient(112deg,#e8f9f6,#ffffff);color:#172c44 !important;
  transition:transform .2s,border-color .2s,box-shadow .2s;
  animation:boReveal .5s ease both
}
.member:nth-child(2){animation-delay:.05s}.member:nth-child(3){animation-delay:.10s}.member:nth-child(4){animation-delay:.15s}.member:nth-child(5){animation-delay:.20s}.member:nth-child(6){animation-delay:.25s}
.member:hover{transform:translateY(-3px);border-color:var(--bo-teal);box-shadow:0 8px 24px rgba(38,205,181,.15)}
@keyframes boHero{0%,100%{background-position:0% 40%}50%{background-position:100% 65%}}
@keyframes boGrid{to{background-position:32px 32px}}
@keyframes boGlow{0%,100%{transform:translate(0,0) scale(1)}50%{transform:translate(-18%,12%) scale(1.15)}}
@keyframes boReveal{from{transform:translateY(6px)}to{transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}
@media(max-width:600px){.hero{padding:25px}.block-container{padding-top:1.8rem}.hero h1{letter-spacing:-1px}.teamgrid{grid-template-columns:1fr}}
</style>
"""
def apply():
    st.markdown(CSS,unsafe_allow_html=True)

def home():
    logo=Path(__file__).with_name("nmims_logo.png")
    a,b=st.columns([1,5],vertical_alignment="center")
    with a: st.image(str(logo),width=136)
    with b:
        st.subheader("SVKM’s NMIMS Bengaluru")
        st.caption("School of Business Management · MBA 2025–2027 · Financial Analytics")
    st.markdown('<div class="hero"><div class="eyebrow">FINANCIAL ANALYTICS | BANKING SECTOR</div><h1>BankOptima Pro</h1><p>Banking Portfolio Intelligence &amp; Financial Econometrics</p><p>Explore the risk–return trade-off, model price and volatility dynamics, analyze long-run relationships and simulate trading strategies for 25 Indian banks.</p></div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    a.metric("Indian banks",25);b.metric("Portfolio strategies",5);c.metric("Econometric models",5)
    st.markdown(f'<div class="faculty">INSTRUCTED BY<br><strong>{FACULTY}</strong></div>',unsafe_allow_html=True)
    st.subheader("Project team")
    st.markdown('<div class="teamgrid">'+''.join(f'<div class="member">{n}</div>' for n in MEMBERS)+'</div>',unsafe_allow_html=True)
    st.subheader("Explore the platform")
    a,b,c=st.columns(3)
    with a:
        st.markdown("#### Portfolio intelligence")
        st.write("Portfolio weights, efficient frontier, risk metrics, benchmarks, backtesting and Excel export.")
        st.button("Open portfolio dashboard",key="home_port",width="stretch",type="primary",on_click=lambda:st.session_state.update(nav="Portfolio intelligence"))
    with b:
        st.markdown("#### ARMA / ARIMA")
        st.write("Stationarity, ACF and PACF, model order, price or return forecasting and validation.")
        st.button("Open forecasting lab",key="home_mean",width="stretch",on_click=lambda:st.session_state.update(nav="ARMA & ARIMA"))
    with c:
        st.markdown("#### ARCH / GARCH")
        st.write("Volatility clustering, ARCH-LM, conditional volatility and volatility forecasts.")
        st.button("Open volatility lab",key="home_vol",width="stretch",on_click=lambda:st.session_state.update(nav="ARCH & GARCH"))
    a,b=st.columns(2)
    with a:
        st.markdown("#### ARDL modelling")
        st.write("Market and macro factors, stationarity, short-run effects and bounds testing.")
        st.button("Open ARDL lab",key="home_ardl",width="stretch",on_click=lambda:st.session_state.update(nav="ARDL modelling"))
    with b:
        st.markdown("#### Algorithmic trading")
        st.write("Five rule-based strategies, historical execution signals, trading costs and equity curves.")
        st.button("Open trading lab",key="home_trade",width="stretch",on_click=lambda:st.session_state.update(nav="Algorithmic trading"))
    st.divider()
    st.caption("Academic project · Yahoo Finance (historical daily data) · Educational analysis, not investment advice. Inspired by the FINA teaching template by Joshith Gopidi (MIT). NMIMS logo supplied by the project team; academic project, not an official university service.")
