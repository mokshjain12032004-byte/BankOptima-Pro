"""Time series and conditional-volatility models, with explicit units."""
import warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller, acf, pacf
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from arch import arch_model

def series_inputs(prices):
    p=pd.Series(prices).sort_index().astype(float)
    p=p.where(np.isfinite(p)&(p>0)).dropna()
    if len(p)<120: raise ValueError("At least 120 valid daily prices are required. Choose a longer horizon.")
    return p,100*np.log(p).diff().dropna()

def adf_table(series,label):
    s=pd.Series(series).dropna().astype(float)
    if s.nunique()<2: raise ValueError("The series is constant; stationarity test cannot run.")
    stat,p,lag,n,critical,_=adfuller(s,autolag="AIC")
    return {"Series":label,"ADF statistic":stat,"p-value":p,"Lags":lag,"Observations":n,"5% critical":critical,
            "Decision (5%)":"Reject unit-root null" if p<.05 else "Do not reject unit-root null"}

def correlogram(series):
    s=np.asarray(pd.Series(series).dropna())
    lags=min(30,len(s)//3)
    return pd.DataFrame({"Lag":np.arange(lags+1),"ACF":acf(s,nlags=lags,fft=True),"PACF":pacf(s,nlags=lags,method="ywm")})

def _fit(series,order):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fit=ARIMA(np.asarray(series,dtype=float),order=order).fit()
    converged=bool(fit.mle_retvals.get("converged",True))
    notes=[str(w.message) for w in caught if "converg" in str(w.message).lower()]
    if not converged: notes.append("Optimizer did not converge; interpret cautiously or choose a simpler order.")
    return fit,converged,notes

def mean_model(prices,kind,p,d,q,horizon):
    price,ret=series_inputs(prices)
    if kind not in ("ARMA","ARIMA"): raise ValueError("Unknown mean model")
    y=ret if kind=="ARMA" else price
    order=(int(p),0 if kind=="ARMA" else int(d),int(q))
    split=int(len(y)*.8)
    train=y.iloc[:split]; test=y.iloc[split:]
    if len(train)<85: raise ValueError("Insufficient training data.")
    trainfit,conv_train,notes_train=_fit(train,order)
    pred=np.asarray(trainfit.get_forecast(len(test)).predicted_mean)
    actual=test.to_numpy(); errors=actual-pred
    evaluation={"MAE":np.mean(np.abs(errors)),"RMSE":np.sqrt(np.mean(errors**2))}
    if kind=="ARIMA": evaluation["MAPE (%)"]=np.mean(np.abs(errors/actual))*100
    naive=np.full(len(test),train.iloc[-1] if kind=="ARIMA" else 0.)
    evaluation["Naive RMSE"]=np.sqrt(np.mean((actual-naive)**2))
    fit,converged,notes=_fit(y,order)
    forecast=fit.get_forecast(horizon)
    ci=np.asarray(forecast.conf_int(alpha=.05))
    future=pd.DataFrame({"Forecast":np.asarray(forecast.predicted_mean),"Lower 95%":ci[:,0],"Upper 95%":ci[:,1]},index=pd.RangeIndex(1,horizon+1,name="Future observation"))
    residual=pd.Series(np.asarray(fit.resid),index=y.index,name="Residual").iloc[max(order[1],1):]
    diff=y.copy()
    for _ in range(order[1]): diff=diff.diff().dropna()
    diagnostics=pd.DataFrame([adf_table(price,"Adjusted price (INR)"),adf_table(ret,"Log return (%)")]+([adf_table(diff,"Model-differenced price")] if kind=="ARIMA" and d else []))
    lb=acorr_ljungbox(residual,lags=[10],model_df=p+q,return_df=True)
    params=pd.DataFrame({"Coefficient":np.asarray(fit.params),"Std error":np.asarray(fit.bse),"p-value":np.asarray(fit.pvalues)},index=fit.param_names)
    return {"input":y,"test":pd.DataFrame({"Actual":actual,"Predicted":pred,"Naive baseline":naive},index=test.index),"forecast":future,
            "evaluation":evaluation,"aic":fit.aic,"bic":fit.bic,"params":params,"adf":diagnostics,"correlation":correlogram(diff),"residual":residual,
            "ljungbox":lb,"converged":converged and conv_train,"notes":notes+notes_train,"summary":fit.summary().as_text(),"order":order}

def volatility_model(prices,kind,p,q,horizon):
    price,ret=series_inputs(prices)
    if kind not in ("ARCH","GARCH"): raise ValueError("Unknown volatility model")
    model=arch_model(ret,mean="Constant",vol=kind,p=int(p),q=0 if kind=="ARCH" else int(q),dist="normal",rescale=False)
    fit=model.fit(disp="off",show_warning=False)
    vol=pd.Series(fit.conditional_volatility,index=ret.index,name="Conditional volatility (%)")
    forecast=fit.forecast(horizon=int(horizon),reindex=False,method="analytic")
    variance=forecast.variance.iloc[-1].to_numpy()
    future=pd.DataFrame({"Forecast daily variance (%²)":variance,"Forecast daily volatility (%)":np.sqrt(np.maximum(variance,0))},index=pd.RangeIndex(1,horizon+1,name="Future observation"))
    params=pd.DataFrame({"Coefficient":fit.params,"Std error":fit.std_err,"p-value":fit.pvalues})
    persistence=float(fit.params[[s.startswith(("alpha[","beta[")) for s in fit.params.index]].sum())
    test=het_arch(ret-ret.mean(),nlags=10)
    resid=pd.Series(fit.std_resid,index=ret.index).dropna()
    post=het_arch(resid,nlags=10)
    return {"returns":ret,"volatility":vol,"forecast":future,"params":params,"aic":fit.aic,"bic":fit.bic,"persistence":persistence,
            "arch_lm":pd.DataFrame({"LM statistic":[test[0],post[0]],"p-value":[test[1],post[1]]},index=["Demeaned log returns","Standardized model residuals"]),
            "residual":resid,"ljungbox":acorr_ljungbox(resid**2,lags=[10],return_df=True),"converged":fit.convergence_flag==0,
            "summary":str(fit.summary())}
