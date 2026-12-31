import sys
import numpy as np,pandas as pd
from scipy.stats import norm
from pathlib import Path
P=Path(__file__).resolve().parent
f=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent/'data/master_with_ovi.csv'
x=pd.read_csv(f,parse_dates=['date','next_date']).sort_values('date').reset_index(drop=True)
assert not x.date.duplicated().any()
x['pos']=np.arange(len(x))
x['year']=x.date.dt.year
x['A']=np.where(x.log_high252<=0,np.exp(x.log_high252/.02),0.)
x['d']=100*x.log_high252
x['BH']=x.break_high252
x['BL']=x.break_low252
x['z']=(np.log(x.vix)-np.log(x.loc[x.ovi_valid==1,'vix']).mean())/np.log(x.loc[x.ovi_valid==1,'vix']).std(ddof=0)
x['DTE']=(x.dte-30)/10.
x['DTE2']=x.DTE**2
for v in ['A','d','BH','BL']:x[v+'z']=x[v]*x.z
x['log_put']=np.log(x.put_volume.where(x.put_volume>0))
x['log_call']=np.log(x.call_volume.where(x.call_volume>0))
v=x[x.ovi_valid==1].copy()
assert len(v)==3960
assert np.allclose(v.ovi,v.log_put-v.log_call,atol=1e-12)
controls=['BH','BL','d','return_pct','hv20','z','mom20','mom60','DTE','DTE2']
primary=['A']+controls
rows=[];coef=[];contrast=[];diagnostics=[]
def fit(name,data,y,cols,L=10,evals=None):
    data=data.copy()
    design=pd.concat([pd.Series(1.,index=data.index,name='const'),data[cols].astype(float),pd.get_dummies(data.year,prefix='year',drop_first=True,dtype=float)],axis=1)
    X=design.to_numpy();Y=data[y].to_numpy()
    assert np.isfinite(X).all() and np.isfinite(Y).all()
    n,k=X.shape;assert np.linalg.matrix_rank(X)==k,(name,n,k,np.linalg.matrix_rank(X))
    b=np.linalg.lstsq(X,Y,rcond=None)[0];e=Y-X@b
    bread=np.linalg.inv(X.T@X)
    # Retain original-session spacing, zero scores for missing rows, but n = fitted observations.
    S=np.zeros((int(data.pos.max()-data.pos.min()+1),k))
    S[(data.pos-data.pos.min()).to_numpy().astype(int)]=X*e[:,None]
    meat=S.T@S
    for l in range(1,L+1):
        a=S[l:].T@S[:-l];meat+=(1-l/(L+1))*(a+a.T)
    cov=(n/(n-k))*bread@meat@bread
    se=np.sqrt(np.maximum(np.diag(cov),0));names=list(design.columns)
    R2=1-(e@e)/((Y-Y.mean())@(Y-Y.mean()))
    for i,c in enumerate(names):
        coef.append(dict(model=name,outcome=y,term=c,n=n,beta=b[i],se=se[i],low=b[i]-1.96*se[i],high=b[i]+1.96*se[i],p=2*norm.sf(abs(b[i]/se[i])) if se[i]>0 else np.nan))
    def con(label,values):
        a=np.zeros(k)
        for c,w in values.items(): a[names.index(c)]=w
        est=a@b;std=np.sqrt(max(a@cov@a,0));
        contrast.append(dict(model=name,outcome=y,contrast=label,n=n,estimate=est,se=std,low=est-1.96*std,high=est+1.96*std,p=2*norm.sf(abs(est/std)) if std else np.nan))
    if 'A' in names:
        con('A_unit',{'A':1})
        if 'BH' in names:con('high_breakout_vs_limit',{'BH':1,'A':-1})
        # Derived fitted contrast, not an additional model/test: d from -4% to -1% log distance.
        if 'd' in names:
            shift=np.exp(-.01/.02)-np.exp(-.04/.02)
            con('approach_minus4_to_minus1',{'A':shift,'d':3})
    if 'Az' in names:
        con('A_z_interaction',{'Az':1})
        for z in [-1,0,1]:
            con(f'A_at_z_{z:+d}',{'A':1,'Az':z})
            con(f'approach_at_z_{z:+d}',{'A':shift,'d':3,'Az':shift*z,'dz':3*z})
    if 'near_high252' in names:
        con('near_high_indicator',{'near_high252':1})
        con('high_breakout_vs_near_high',{'BH':1,'near_high252':-1})
    if 'L_A' in names:con('lagged_A_unit',{'L_A':1})
    rows.append(dict(model=name,outcome=y,n=n,k=k,r2=R2,adj_r2=1-(1-R2)*(n-1)/(n-k),hac_lag=L,first=str(data.date.min().date()),last=str(data.date.max().date())))
    diagnostics.append(dict(model=name,condition_number=float(np.linalg.cond(X)),residual_lag1=float(np.corrcoef(e[1:],e[:-1])[0,1]),rmse=float(np.sqrt(np.mean(e**2)))))
    return b
fit('primary',v,'ovi',primary)
fit('omit_distance',v,'ovi',[c for c in primary if c!='d'])
fit('volatility_interaction',v,'ovi',primary+['Az','dz','BHz','BLz'])
fit('2014plus',v[v.year>=2014],'ovi',primary)
w=v.copy();lo,hi=w.ovi.quantile([.01,.99]);w['ovi_winsor']=w.ovi.clip(lo,hi)
fit('winsor_1pct',w,'ovi_winsor',primary)
fit('near_high_indicator',v,'ovi',['near_high252']+controls)
fit('primary_hac20',v,'ovi',primary,L=20)
fit('log_put',v,'log_put',primary)
fit('log_call',v,'log_call',primary)
for label,first,last in [('2011_2019',2011,2019),('2020_2022',2020,2022),('2023_2026',2023,2026)]:
 fit(label,v[v.year.between(first,last)],'ovi',primary)
lagvars=['A','BH','BL','d','return_pct','hv20','z','mom20','mom60','DTE','DTE2','ovi']
for c in lagvars:x['L_'+c]=x[c].shift(1)
lag=x[(x.ovi_valid==1)&(x.ovi_valid.shift(1)==1)].copy()
fit('lagged',lag,'ovi',['L_'+c for c in lagvars]+['DTE','DTE2'])
pd.DataFrame(rows).to_csv(P/'model_summary.csv',index=False)
pd.DataFrame(coef).to_csv(P/'coefficients.csv',index=False)
pd.DataFrame(contrast).to_csv(P/'contrasts.csv',index=False)
pd.DataFrame(diagnostics).to_csv(P/'diagnostics.csv',index=False)
print('Winsor bounds',lo,hi,'z log VIX center / sd',np.log(v.vix).mean(),np.log(v.vix).std(ddof=0))
print(pd.DataFrame(rows).to_string(index=False))
print(pd.DataFrame(contrast).to_string(index=False))
