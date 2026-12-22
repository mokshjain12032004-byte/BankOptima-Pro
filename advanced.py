"""Educational ARDL inference and lagged-signal backtests."""
import numpy as np
import pandas as pd
from statsmodels.tsa.ardl import ARDL, UECM
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import acorr_ljungbox
from engine import stats

FACTORS={"^NSEBANK":"Nifty Bank","^NSEI":"Nifty 50","INR=X":"USD/INR","BZ=F":"Brent crude futures","GC=F":"Gold futures"}
STRATEGIES=["SMA crossover","EMA crossover","RSI","MACD","Bollinger Bands"]

def demo_factors(prices, symbols):
    rng=np.random.default_rng(332)
    out=prices.copy()
    for i,s in enumerate(symbols):
        if s not in out or out[s].isna().all():
            out[s]=(100+i*20)*np.exp(np.cumsum(rng.normal(.0002,.01,len(out))))
    return out

def aligned_logs(raw,bank,factors,frequency):
    data=raw.reindex(columns=[bank,*factors]).apply(pd.to_numeric,errors="coerce")
    data=data.where(np.isfinite(data)&(data>0)).dropna().sort_index()
    if frequency=="Monthly":
        periods=data.index.to_period("M")
        data=data.groupby(periods).last()
        # Discard partial boundary months; no forward fill.
        if len(data)>2: data=data.iloc[1:-1]
        if len(data)>1 and (np.diff(data.index.asi8)>1).any():
            raise ValueError("Missing entire months in the common sample. Change factors or timeframe.")
        data.index=data.index.to_timestamp("M")
    if len(data)<60: raise ValueError("Need at least 60 common observations. Try a longer horizon or daily frequency.")
    return np.log(data.rename(columns={bank:"Bank price",**FACTORS}))

def _adf(s):
    if s.nunique()<3: return np.nan
    try: return float(adfuller(s.dropna(),autolag="AIC")[1])
    except (ValueError,np.linalg.LinAlgError): return np.nan

def fit_ardl(data,p=1,q=1,selection="Manual",maxlag=3):
    y=data.iloc[:,0]; x=data.iloc[:,1:]
    if len(x.columns)<1 or len(x.columns)>5 or len(data)<60: raise ValueError("Need 1–5 factors and at least 60 observations.")
    tests=[]
    for col in data:
        level=_adf(data[col]); diff=_adf(data[col].diff())
        order="I(0)" if level<.05 else "I(1)" if diff<.05 else "Unresolved / possible I(2)"
        tests.append([col,level,diff,order])
    stationarity=pd.DataFrame(tests,columns=["Variable","ADF level p","ADF first difference p","Classification"])
    if (stationarity.Classification=="Unresolved / possible I(2)").any():
        return {"stationarity":stationarity,"blocked":True,"reason":"At least one series is not confirmed I(0) or I(1) by the ADF screening; level ARDL/bounds inference withheld."}
    grid=[]
    if selection!="Manual":
        for i in range(1,maxlag+1):
            for j in range(1,maxlag+1):
                try:
                    f=ARDL(y,i,x,order=j,trend="c",hold_back=maxlag).fit()
                    grid.append((i,j,f.aic,f.bic))
                except (ValueError,np.linalg.LinAlgError): continue
        if not grid: raise ValueError("No feasible lag specification.")
        selected=min(grid,key=lambda a:a[2 if selection=="AIC" else 3]);p,q=selected[:2]
    fit=ARDL(y,p,x,order=q,trend="c").fit()
    params=pd.DataFrame({"Coefficient":fit.params,"Std error":fit.bse,"p-value":fit.pvalues})
    fitted=fit.fittedvalues; res=fit.resid
    diagnostics=acorr_ljungbox(res,lags=[min(10,len(res)//5)],return_df=True)
    u=UECM.from_ardl(fit.model).fit()
    ecm=pd.DataFrame({"Coefficient":u.params,"Std error":u.bse,"p-value":u.pvalues})
    denominator=float(u.params.iloc[1])
    longrun=pd.DataFrame({"Long-run elasticity (conditional)": [-float(u.params.iloc[2+i])/denominator if abs(denominator)>1e-10 else np.nan for i in range(len(x.columns))]},index=x.columns)
    bounds=None;critical=pd.DataFrame();decision="Not applicable: dependent variable classified I(0)."
    if stationarity.Classification.iloc[0]=="I(1)":
        try:
            b=u.bounds_test(case=3)
            critical=b.critical_values if hasattr(b,"critical_values") else b.crit_vals
            row=critical.loc[95.0] if 95.0 in critical.index else critical.iloc[(np.abs(np.asarray(critical.index,dtype=float)-95)).argmin()]
            lower,upper=float(row.iloc[0]),float(row.iloc[1]);bounds=float(b.statistic if hasattr(b,"statistic") else b.stat)
            decision=("Above upper bound: evidence of a levels relationship" if bounds>upper else
                      "Below lower bound: no evidence of a levels relationship" if bounds<lower else "Inconclusive: between bounds")
        except Exception as e: decision=f"Bounds test unavailable: {e}"
    return {"blocked":False,"stationarity":stationarity,"p":p,"q":q,"aic":fit.aic,"bic":fit.bic,"coefficients":params,
      "fit":pd.DataFrame({"Actual log price":y.reindex(fitted.index),"Fitted log price":fitted,"Residual":res}),
      "diagnostics":diagnostics,"ecm":ecm,"longrun":longrun,"adjustment":denominator,"bounds":bounds,"critical":critical,"decision":decision,
      "supported":bool(bounds is not None and decision.startswith("Above") and denominator<0),"lag_grid":pd.DataFrame(grid,columns=["p","q","AIC","BIC"]),"summary":fit.summary().as_text()}

def trading(prices,strategy,fast=20,slow=50,period=14,low=30,high=70,width=2.,fee=.001,capital=100000.,rf=.065):
    p=pd.Series(prices).astype(float).sort_index();p=p.where(np.isfinite(p)&(p>0)).dropna()
    if len(p)<max(slow,period,35)+5: raise ValueError("Not enough daily prices for selected lookback windows.")
    if not 0<=fee<.1 or capital<=0 or fast>=slow or low>=high: raise ValueError("Invalid parameters.")
    indicators=pd.DataFrame(index=p.index)
    if strategy in ("SMA crossover","EMA crossover"):
        if strategy.startswith("SMA"):
            a=p.rolling(fast).mean(); b=p.rolling(slow).mean()
        else:
            a=p.ewm(span=fast,min_periods=fast,adjust=False).mean(); b=p.ewm(span=slow,min_periods=slow,adjust=False).mean()
        indicators["Fast"]=a;indicators["Slow"]=b; buy=a>b;sell=a<b
    elif strategy=="RSI":
        ch=p.diff(); gain=ch.clip(lower=0).ewm(alpha=1/period,adjust=False,min_periods=period).mean();loss=(-ch.clip(upper=0)).ewm(alpha=1/period,adjust=False,min_periods=period).mean()
        r=100-100/(1+gain/loss.replace(0,np.nan));r=r.mask((loss==0)&(gain>0),100).mask((loss==0)&(gain==0),50)
        indicators["RSI"]=r;buy=r<low;sell=r>high
    elif strategy=="MACD":
        m=p.ewm(span=12,min_periods=12,adjust=False).mean()-p.ewm(span=26,min_periods=26,adjust=False).mean();sig=m.ewm(span=9,min_periods=9,adjust=False).mean()
        indicators["MACD"]=m;indicators["Signal line"]=sig;buy=m>sig;sell=m<sig
    elif strategy=="Bollinger Bands":
        mid=p.rolling(period).mean();std=p.rolling(period).std(ddof=0);upper=mid+width*std;lower=mid-width*std
        indicators["Middle"]=mid;indicators["Upper"]=upper;indicators["Lower"]=lower;buy=p<lower;sell=p>upper
    else: raise ValueError("Unknown strategy.")
    ready=indicators.notna().all(axis=1); first=ready[ready].index[0]
    target=[];holding=0
    for ok,b,s in zip(ready,buy,sell):
        if ok:
            if b:holding=1
            elif s:holding=0
        target.append(holding)
    signals=pd.Series(target,index=p.index)
    position=signals.shift(1).fillna(0)
    turnover=position.diff().abs().fillna(position.abs())
    returns=p.pct_change().fillna(0)
    gross=position.shift(1).fillna(0)*returns
    net=(1+gross)*(1-fee*turnover)-1
    # Common evaluation begins on first possible next-close fill; buy-hold also enters then.
    ix=p.index.get_loc(first)+1
    if ix>=len(p)-1: raise ValueError("Insufficient post-warmup observations.")
    net=net.iloc[ix:]; benchmark=returns.iloc[ix:].copy();benchmark.iloc[0]=-fee
    result=pd.DataFrame({"Adjusted close":p,"Target signal at close":signals,"Position after close":position,"Turnover":turnover,"Strategy net return":net,"Buy & hold return":benchmark}).iloc[ix:]
    result["Strategy equity"]=capital*(1+net).cumprod();result["Buy & hold equity"]=capital*(1+benchmark).cumprod()
    result["Strategy drawdown"]=result["Strategy equity"]/result["Strategy equity"].cummax().clip(lower=capital)-1
    result["Buy & hold drawdown"]=result["Buy & hold equity"]/result["Buy & hold equity"].cummax().clip(lower=capital)-1
    ledger=[];entry=None
    for date,row in result.iterrows():
        if row.Turnover>0:
            if row["Position after close"]==1:
                entry=(date,row["Adjusted close"]);ledger.append([date,"BUY",row["Adjusted close"],np.nan])
            else:
                rr=(row["Adjusted close"]/entry[1])*(1-fee)**2-1 if entry else np.nan
                ledger.append([date,"SELL",row["Adjusted close"],rr]);entry=None
    trades=pd.DataFrame(ledger,columns=["Execution date","Action","Adjusted close","Closed trade net return"])
    closed=trades["Closed trade net return"].dropna()
    metrics=pd.DataFrame({"Strategy":stats(net,rf),"Buy & hold":stats(benchmark,rf)}).T
    return {"history":result,"indicators":indicators.reindex(result.index),"trades":trades,"metrics":metrics,"closed":len(closed),"win_rate":float((closed>0).mean()) if len(closed) else np.nan}
