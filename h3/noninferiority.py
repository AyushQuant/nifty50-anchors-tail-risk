import sys
from pathlib import Path
import pandas as pd,numpy as np
from scipy.stats import norm
from scipy.optimize import brentq
P=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent/'forecast/forecasts.csv'
x=pd.read_csv(src,parse_dates=['date','next_date']).sort_values(['start','next_date'])
assert x.groupby(['start','target_split']).size().to_dict()=={(2011,'test'):989,(2011,'validation'):746,(2014,'test'):989,(2014,'validation'):746}
assert not x.duplicated(['start','next_date']).any()
pairs=[('BO','BAX'),('BO','BAO'),('BAO','BAX'),('B','BAX')]
margins=[0,.0025,.005,.01,.02,.03]
def loss(y,q):
    u=y-q
    return np.maximum(.05*u,-.95*u)
def hac_cov(L,mask,lag):
    N=len(L);n=int(mask.sum());mean=L[mask].mean(0)
    # Preserve session spacing within the archived common forecast grid.
    G=np.zeros_like(L);G[mask]=L[mask]-mean
    S=G.T@G
    for l in range(1,min(lag,N-1)+1):
        C=G[l:].T@G[:-l];S+=(1-l/(lag+1))*(C+C.T)
    return mean,S/(n*n) 
def test(mean,cov,delta,alpha=.05):
    v=np.array([1.,-(1.+delta)]);D=v@mean;se=np.sqrt(max(v@cov@v,0.))
    Z=D/se if se>0 else np.nan;p=norm.cdf(Z);U=D+norm.ppf(1-alpha)*se
    return D,se,Z,p,U
def bound(mean,cov,alpha):
    objective=lambda d:test(mean,cov,d,alpha)[4]
    # Invert one-sided tests; root is the estimated upper confidence limit for relative loss minus one.
    lo=-.99;hi=2.
    if objective(lo)<0 or objective(hi)>0:return np.nan
    grid=np.linspace(lo,hi,300)
    if (np.diff([objective(v) for v in grid])>1e-10).any():
        # Conservatively avoid reporting an inverted bound with nonmonotone test behavior.
        return np.nan
    return brentq(objective,lo,hi)
grid=[];summ=[]
for (start,split),z in x.groupby(['start','target_split'],sort=True):
    y=z.target_pct.to_numpy()
    for R,F in pairs:
        L=np.column_stack([loss(y,z[R].to_numpy()),loss(y,z[F].to_numpy())])
        for subgroup in ['all','near_high'] if (R,F)==('BO','BAX') else ['all']:
            mask=np.ones(len(z),dtype=bool) if subgroup=='all' else z.near_high252.to_numpy()==1
            for lag in [10,20]:
                mean,cov=hac_cov(L,mask,lag)
                n=int(mask.sum())
                relative=(mean[0]/mean[1]-1)*100
                common=dict(start=start,split=split,reduced=R,full=F,subgroup=subgroup,n=n,hac_lag=lag,reduced_loss=mean[0],full_loss=mean[1],observed_relative_loss_pct=relative,violations_reduced=int((y[mask]<z[R].to_numpy()[mask]).sum()),violations_full=int((y[mask]<z[F].to_numpy()[mask]).sum()))
                summ.append(dict(**common,upper95_relative_loss_pct=100*bound(mean,cov,.05),upper97_5_relative_loss_pct=100*bound(mean,cov,.025)))
                for delta in margins:
                    D,se,Z,p,U=test(mean,cov,delta,.05)
                    grid.append(dict(**common,margin_pct=100*delta,difference_minus_margin=D,se=se,z_stat=Z,p_one_sided=p,upper95_d_minus_margin=U,noninferior_nominal_5pct=bool(p<.05),noninferior_nominal_2_5pct=bool(p<.025)))
g=pd.DataFrame(grid);s=pd.DataFrame(summ)
g.to_csv(P/'margin_sensitivity.csv',index=False);s.to_csv(P/'upper_bounds.csv',index=False)
print('Primary contrast, HAC10, all dates:')
print(s.query('reduced=="BO" & full=="BAX" & subgroup=="all" & hac_lag==10').to_string(index=False,float_format=lambda v:f'{v:.6f}'))
print('\nPrimary margin tests:')
print(g.query('reduced=="BO" & full=="BAX" & subgroup=="all" & hac_lag==10')[['start','split','margin_pct','p_one_sided','noninferior_nominal_5pct']].to_string(index=False,float_format=lambda v:f'{v:.6f}'))
print('\nAll 1% sensitivity tests (HAC10/20):')
print(g.query('margin_pct==1.0')[['start','split','reduced','full','subgroup','n','hac_lag','p_one_sided','noninferior_nominal_5pct']].to_string(index=False,float_format=lambda v:f'{v:.6f}'))
