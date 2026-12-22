"""Visual styling and academic introduction."""
from pathlib import Path
import streamlit as st
from team import MEMBERS,FACULTY

PALETTE=["#27C7AD","#5C91F0","#F6BE56","#A78BFA","#FB7185","#59B8E8","#88C76A","#E98C4B"]
CSS="""
<style>
.block-container{padding-top:2rem;max-width:1480px;padding-bottom:3rem}
[data-testid="stAppViewContainer"]{background:radial-gradient(ellipse at 90% 0%,rgba(21,101,114,.16),transparent 45%)}
[data-testid="stSidebar"]{border-right:1px solid rgba(148,163,184,.24)}
[data-testid="stMetric"]{border:1px solid rgba(120,160,180,.28);border-radius:16px;padding:18px;background:rgba(72,120,150,.06);transition:transform .2s,border-color .2s}
[data-testid="stMetric"]:hover{transform:translateY(-3px);border-color:#27C7AD}
[data-testid="stTabs"] button{font-weight:600}
.stButton button{border-radius:10px;transition:transform .2s,box-shadow .2s}
.stButton button:hover{transform:translateY(-2px);box-shadow:0 5px 15px #14b8a633}
.hero{position:relative;overflow:hidden;border:1px solid #265266;border-radius:24px;background:linear-gradient(110deg,#0b2035,#12465c,#0b2035);background-size:200% 200%;padding:42px;color:#edf7ff;animation:gradient 14s ease infinite;box-shadow:0 12px 32px #001b2920}
.hero h1{font-size:clamp(32px,5vw,58px);line-height:1.05;letter-spacing:-1.5px;color:#fff;margin:10px 0}
.hero p{font-size:17px;color:#d2e6ee;max-width:850px;margin:12px 0 0}
.eyebrow{color:#73edcf;font-size:12px;font-weight:800;letter-spacing:2px}
.faculty{margin:20px 0;border-left:4px solid #E8BD6D;padding:18px 22px;background:rgba(232,189,109,.08);border-radius:10px;}
.faculty strong{font-size:23px}
.teamgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:10px 0 24px}
.member{padding:17px;border:1px solid rgba(132,171,188,.35);border-radius:12px;font-weight:600;transition:transform .2s;background:rgba(148,163,184,.07)}
.member:hover{transform:translateY(-3px)}
@keyframes gradient{0%,100%{background-position:0% 50%}50%{background-position:100% 50%}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}
@media(max-width:600px){.hero{padding:24px}}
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
    st.markdown('<div class="hero"><div class="eyebrow">FINANCIAL ANALYTICS | BANKING SECTOR</div><h1>BankOptima Pro</h1><p>Banking Portfolio Intelligence &amp; Financial Econometrics</p><p>Explore the risk–return trade-off, model price dynamics and forecast conditional volatility for 25 Indian banks.</p></div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    a.metric("Indian banks",25);b.metric("Portfolio strategies",5);c.metric("Econometric models",4)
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
    st.divider()
    st.caption("Academic project · Yahoo Finance (historical daily data) · Educational analysis, not investment advice. Inspired by the FINA teaching template by Joshith Gopidi (MIT). NMIMS logo supplied by the project team; academic project, not an official university service.")
