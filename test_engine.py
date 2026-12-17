import numpy as np
import pandas as pd
from engine import *

def sample():
    p=demo_prices(list(BANKS)+[BENCH],"2020-01-01","2025-01-01")
    return p,prepare(p,list(BANKS),"2020-01-01","2025-01-01")[1]

def test_25_banks_and_constraints():
    p,r=sample()
    assert len(r.columns)==25 and len(r)>1000
    mu,cov=moments(r)
    for model in ["Maximum Sharpe","Minimum variance","Equal weight","Maximum return"]:
        w=solve(r,model,.065,.2)
        assert np.isclose(w.sum(),1) and (w>=-1e-8).all() and (w<=.200001).all()
    v=solve(r,"Minimum variance",cap=.2)
    assert v@cov@v<=np.ones(25)@cov@np.ones(25)/625+1e-8
    w=solve(r,"Target return",cap=.2,target=mu.mean())
    assert abs(w@mu-mu.mean())<1e-6
    assert len(frontier(r,.065,.2))>=20

def test_missing_dates_and_listing():
    p,r=sample();p.loc[:"2023-02-01","JSFB.NS"]=np.nan
    p.iloc[100,p.columns.get_loc("SBIN.NS")]=np.nan
    _,rr,report=prepare(p,list(BANKS),"2020-01-01","2025-01-01")
    assert not report.loc["JSFB.NS","Included"]
    assert p.index[100] not in rr.index and p.index[101] not in rr.index

def test_backtest_no_lookahead():
    _,r=sample()
    w,a,b,split=backtest(r,"Minimum variance",.065,.2)
    revised=r.copy();revised.loc[split:]*=2
    w2,*_=backtest(revised,"Minimum variance",.065,.2)
    assert np.allclose(w,w2)
    assert np.allclose(a,r.loc[split:]@w)

def test_drawdown_var():
    m=stats(pd.Series([-.1,.1,-.2,.3]),.065)
    assert m["Max drawdown"]<-.20 and m["Daily VaR 95% (loss)"]>0

def test_close_extraction():
    p=pd.DataFrame({"Close":[10,11]},index=pd.date_range("2025-01-01",periods=2))
    assert list(extract_close(p,["SBIN.NS"]).columns)==["SBIN.NS"]
    raw=pd.concat({"Close":pd.DataFrame({"SBIN.NS":[10,11],"PNB.NS":[2,3]},index=p.index)},axis=1)
    assert extract_close(raw,["SBIN.NS","PNB.NS"]).shape==(2,2)
