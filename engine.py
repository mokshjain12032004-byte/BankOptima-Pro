"""BankOptima Pro financial calculations. All returns and weights are decimals."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize, linprog

BANKS = {
    "SBIN.NS": ("State Bank of India", "PSU"), "PNB.NS": ("Punjab National Bank", "PSU"),
    "BANKINDIA.NS": ("Bank of India", "PSU"), "IOB.NS": ("Indian Overseas Bank", "PSU"),
    "BANKBARODA.NS": ("Bank of Baroda", "PSU"), "CANBK.NS": ("Canara Bank", "PSU"),
    "UNIONBANK.NS": ("Union Bank of India", "PSU"), "INDIANB.NS": ("Indian Bank", "PSU"),
    "CENTRALBK.NS": ("Central Bank of India", "PSU"), "UCOBANK.NS": ("UCO Bank", "PSU"),
    "HDFCBANK.NS": ("HDFC Bank", "Private"), "ICICIBANK.NS": ("ICICI Bank", "Private"),
    "AXISBANK.NS": ("Axis Bank", "Private"), "KOTAKBANK.NS": ("Kotak Mahindra Bank", "Private"),
    "FEDERALBNK.NS": ("Federal Bank", "Private"), "IDFCFIRSTB.NS": ("IDFC First Bank", "Private"),
    "INDUSINDBK.NS": ("IndusInd Bank", "Private"), "YESBANK.NS": ("Yes Bank", "Private"),
    "BANDHANBNK.NS": ("Bandhan Bank", "Private"), "RBLBANK.NS": ("RBL Bank", "Private"),
    "AUBANK.NS": ("AU Small Finance Bank", "SFB"), "UJJIVANSFB.NS": ("Ujjivan SFB", "SFB"),
    "EQUITASBNK.NS": ("Equitas SFB", "SFB"), "JSFB.NS": ("Jana SFB", "SFB"),
    "ESAFSFB.NS": ("ESAF SFB", "SFB"),
}
BENCH = "^NSEBANK"
N = 252

def clean(raw):
    p = raw.copy()
    p.index = pd.to_datetime(p.index).tz_localize(None).normalize()
    p = p[~p.index.duplicated(keep="last")].sort_index().apply(pd.to_numeric, errors="coerce")
    return p.where(np.isfinite(p) & (p > 0)).dropna(how="all")

def extract_close(raw, symbols):
    if raw.empty:
        return pd.DataFrame(columns=symbols)
    if isinstance(raw.columns, pd.MultiIndex):
        for level in range(raw.columns.nlevels):
            if "Close" in raw.columns.get_level_values(level):
                return clean(raw.xs("Close", axis=1, level=level).reindex(columns=symbols))
        return pd.DataFrame(columns=symbols)
    if "Close" in raw and len(symbols) == 1:
        return clean(raw[["Close"]].rename(columns={"Close":symbols[0]}))
    return pd.DataFrame(columns=symbols)

def demo_prices(symbols, start, end):
    # Fixed seed for reproducibility; simulated, NOT market data.
    dates = pd.bdate_range(start, end)
    rng = np.random.default_rng(204)
    common = rng.normal(.00045, .012, len(dates))
    d = {}
    for i, s in enumerate(list(BANKS) + [BENCH]):
        shocks = .65*common + rng.normal(.00015 + (i%7)*.000025, .008+(i%5)*.002, len(dates))
        d[s] = (80+12*i)*np.exp(np.cumsum(shocks))
    return pd.DataFrame(d,index=dates).reindex(columns=symbols)

def prepare(prices, symbols, start, end, strict=True):
    p = clean(prices.reindex(columns=symbols)).loc[pd.Timestamp(start):pd.Timestamp(end)]
    rows=[]
    for s in symbols:
        v=p[s].dropna()
        coverage=len(v)/max(len(p),1)
        full=bool(len(v)>=60 and coverage>=.90 and (v.index[0]-pd.Timestamp(start)).days<=10
                  and (pd.Timestamp(end)-v.index[-1]).days<=10)
        usable=bool(len(v)>=60 and (strict and full or not strict and (pd.Timestamp(end)-v.index[-1]).days<=10))
        rows.append([s,len(v),v.index.min(),v.index.max(),coverage,full,usable])
    report=pd.DataFrame(rows,columns=["Ticker","Observations","First date","Last date","Coverage","Full horizon","Included"]).set_index("Ticker")
    keep=report.index[report.Included].tolist()
    if len(keep)<2:
        return p[keep], pd.DataFrame(columns=keep), report
    # Calculate before complete-case deletion; never forward-fill missing prices.
    r=p[keep].pct_change(fill_method=None).dropna()
    return p[keep],r,report

def moments(r):
    return r.mean().to_numpy()*N, r.cov().to_numpy()*N

def solve(r, model, rf=.065, cap=1., target=None):
    mu,cov=moments(r); n=len(mu)
    if n<2 or len(r)<60 or n*cap<1-1e-9: raise ValueError("Need 2+ stocks, 60+ common returns and a feasible weight cap.")
    x=np.repeat(1/n,n); bounds=[(0,cap)]*n
    var=lambda w: float(w@cov@w)
    vol=lambda w: np.sqrt(max(var(w),1e-16))
    if model=="Equal weight": return x
    if model=="Maximum return":
        result=linprog(-mu,A_eq=[np.ones(n)],b_eq=[1.],bounds=bounds,method="highs")
        if not result.success: raise ValueError(result.message)
        return result.x
    cons=[{"type":"eq","fun":lambda w:w.sum()-1}]
    if model=="Target return":
        if target is None: raise ValueError("Target required.")
        cons.append({"type":"eq","fun":lambda w:w@mu-target})
    obj=(lambda w: -(w@mu-rf)/vol(w)) if model=="Maximum Sharpe" else var
    starts=[x]
    if model=="Maximum Sharpe":
        starts += [solve(r,"Minimum variance",rf,cap),solve(r,"Maximum return",rf,cap)]
    valid=[]
    for seed in starts:
        z=minimize(obj,seed,bounds=bounds,constraints=cons,method="SLSQP",options={"ftol":1e-10,"maxiter":500})
        if z.success and abs(z.x.sum()-1)<1e-6 and np.all(z.x>=-1e-7) and np.all(z.x<=cap+1e-7) and (model!="Target return" or abs(z.x@mu-target)<1e-6):
            valid.append(z.x)
    if not valid: raise ValueError("Optimization did not converge or target is infeasible.")
    return min(valid,key=obj)

def stats(r, rf=.065, benchmark=None):
    r=pd.Series(r).dropna(); wealth=(1+r).cumprod()
    vol=r.std()*np.sqrt(N); ann=r.mean()*N; daily_rf=(1+rf)**(1/N)-1
    excess=r-daily_rf
    downside=np.sqrt(np.mean(np.minimum(excess,0)**2))*np.sqrt(N)
    dd=wealth/wealth.cummax().clip(lower=1)-1
    q=r.quantile(.05)
    out={"Annualized mean return":ann,"CAGR":wealth.iloc[-1]**(N/len(r))-1,"Annualized volatility":vol,
         "Sharpe":(ann-rf)/vol if vol>0 else np.nan,
         "Sortino":(ann-rf)/downside if downside>0 else np.nan,
         "Max drawdown":dd.min(),"Daily VaR 95% (loss)":max(0,-q),
         "Daily CVaR 95% (loss)":max(0,-r[r<=q].mean()),"Total return":wealth.iloc[-1]-1}
    if benchmark is not None:
        b=pd.concat([r.rename("p"),benchmark.rename("b")],axis=1).dropna()
        if len(b)>2 and b.b.var()>0:
            beta=b.p.cov(b.b)/b.b.var(); active=b.p-b.b
            out.update({"Beta":beta,"Jensen alpha":b.p.mean()*N-rf-beta*(b.b.mean()*N-rf),
                        "Information ratio":active.mean()*N/(active.std()*np.sqrt(N)) if active.std()>0 else np.nan,
                        "Treynor":(b.p.mean()*N-rf)/beta if abs(beta)>1e-12 else np.nan})
    return out

def frontier(r,rf,cap,points=25):
    mu,cov=moments(r)
    lo=solve(r,"Minimum variance",rf,cap)@mu; hi=solve(r,"Maximum return",rf,cap)@mu
    rows=[]
    for t in np.linspace(lo,hi,points):
        try:
            w=solve(r,"Target return",rf,cap,t)
            rows.append([np.sqrt(max(w@cov@w,0)),w@mu])
        except ValueError: continue
    return pd.DataFrame(rows,columns=["Risk","Return"])

def random_cloud(r,rf,cap,count=2500):
    mu,cov=moments(r); n=len(mu); rng=np.random.default_rng(42)
    # Convex combinations of random feasible portfolios, including cap-constrained vertices.
    w=rng.dirichlet(np.ones(n),count)
    base=np.repeat(1/n,n)
    for i in range(count):
        peak=w[i].max()
        if peak>cap: w[i]=base+(w[i]-base)*(cap-1/n)/(peak-1/n)
    ret=w@mu; risk=np.sqrt(np.maximum(np.einsum("ij,jk,ik->i",w,cov,w),0))
    return pd.DataFrame({"Risk":risk,"Return":ret,"Sharpe":np.divide(ret-rf,risk,out=np.zeros_like(ret),where=risk>0)})

def backtest(r, model, rf, cap, train_fraction=.7):
    split=int(len(r)*train_fraction)
    if split<60 or len(r)-split<20: raise ValueError("Need at least 60 training and 20 testing returns.")
    w=solve(r.iloc[:split],model,rf,cap)
    return w,r.iloc[split:]@w,r.iloc[split:].mean(axis=1),r.index[split]
