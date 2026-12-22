import numpy as np
import pandas as pd
from advanced import aligned_logs,fit_ardl,trading,STRATEGIES
from engine import demo_prices

def prices():
    return demo_prices(['SBIN.NS'],'2020-01-01','2025-12-01')['SBIN.NS']
def test_all_trading_rules():
    for k in STRATEGIES:
        r=trading(prices(),k)
        assert len(r['history'])>500
        assert (r['history']['Strategy equity']>0).all()
        assert set(r['history']['Position after close'].unique())<={0,1}
def test_lagged_execution_and_cost():
    p=pd.Series(np.arange(100.,250.),index=pd.bdate_range('2024-01-01',periods=150))
    f=trading(p,'SMA crossover',fast=5,slow=10,fee=.01)
    h=f['history']
    assert h.iloc[0]['Turnover']==1
    assert np.isclose(h.iloc[0]['Strategy net return'],-.01)
    assert np.isclose(h.iloc[1]['Strategy net return'],p.pct_change().loc[h.index[1]])
    assert (h['Position after close'].iloc[1:].to_numpy()==h['Target signal at close'].iloc[:-1].to_numpy()).all()
def test_no_future_signal_leak():
    p=prices();lim=p.index[len(p)//2]
    a=trading(p,'SMA crossover')['history']
    b=p.copy();b.loc[lim:]*=2
    b=trading(b,'SMA crossover')['history']
    pd.testing.assert_series_equal(a.loc[:lim].iloc[:-1]['Strategy equity'],b.loc[:lim].iloc[:-1]['Strategy equity'])
def test_ardl_and_bounds():
    rng=np.random.default_rng(56);x=np.cumsum(rng.normal(0,.03,400))+5
    y=.6*x+2+rng.normal(0,.03,400)
    d=pd.DataFrame({'Bank price':y,'Index':x},index=pd.date_range('2024-01-01',periods=400))
    r=fit_ardl(d,1,1,'Manual')
    assert not r['blocked'] and len(r['coefficients'])==4 and r['bounds'] is not None
    assert np.isfinite(r['longrun'].iloc[0,0])
def test_ardl_month_gaps():
    p=pd.DataFrame({'SBIN.NS':prices(),'^NSEBANK':prices()*2})
    d=aligned_logs(p,'SBIN.NS',['^NSEBANK'],'Monthly')
    assert len(d)>60 and d.shape[1]==2
