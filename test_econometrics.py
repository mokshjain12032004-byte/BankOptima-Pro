import numpy as np
import pandas as pd
from engine import demo_prices,BANKS
from econometrics import mean_model,volatility_model
def prices():
    return demo_prices(list(BANKS)[:1],"2024-01-01","2026-01-01").iloc[:,0]
def test_arma_and_arima():
    for kind,d in [('ARMA',0),('ARIMA',1)]:
        a=mean_model(prices(),kind,1,d,1,10)
        assert len(a['forecast'])==10
        assert (a['forecast']['Lower 95%']<=a['forecast']['Forecast']).all()
        assert (a['forecast']['Upper 95%']>=a['forecast']['Forecast']).all()
        assert np.isfinite(a['evaluation']['RMSE'])
        assert len(a['test'])>50 and 'Naive baseline' in a['test']
def test_arch_and_garch():
    for kind,q in [('ARCH',0),('GARCH',1)]:
        a=volatility_model(prices(),kind,1,q,10)
        assert len(a['forecast'])==10
        f=a['forecast'];assert (f.iloc[:,1]>=0).all()
        assert np.allclose(f.iloc[:,1]**2,f.iloc[:,0])
        assert len(a['arch_lm'])==2
def test_holdout_no_future_information():
    p=prices()
    a=mean_model(p,'ARIMA',1,1,0,5)
    changed=p.copy();changed.iloc[int(len(p)*.8):]*=1.3
    b=mean_model(changed,'ARIMA',1,1,0,5)
    assert np.allclose(a['test']['Predicted'],b['test']['Predicted'])
