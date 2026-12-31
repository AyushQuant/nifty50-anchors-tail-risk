import sys, pathlib, numpy as np, pandas as pd
from scipy.stats import norm, chi2
from scipy.special import xlogy
from qr import fit
P=pathlib.Path(__file__).resolve().parent
file=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else P.parent/'data/master_with_ovi.csv'
old_path=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else P.parent/'data/archived_benchmarks.csv'
x=pd.read_csv(file,parse_dates=['date','next_date']).query('paired_ovi==1').sort_values('next_date').reset_index(drop=True)
assert x.groupby('target_split').size().to_dict()=={'test':989,'training':2224,'validation':746}
assert (x.date<x.next_date).all() and not x.date.duplicated().any()
x['constant']=1.;x['log_vix']=np.log(x.vix)
x['A']=np.where(x.log_high252<=0,np.exp(x.log_high252/.02),0.)
x['A_OVI']=x.A*x.ovi
base=['constant','return_pct','hv20','log_vix','mom20','mom60','dte','break_high252','break_low252']
spec={'B':base,'BA':base+['A'],'BO':base+['ovi'],'BAO':base+['A','ovi'],'BAX':base+['A','ovi','A_OVI']}
assert not x[list(set(sum(spec.values(),[])))+['target_pct']].isna().any().any()
all_pred=[];all_coef=[];solvers=[]
for start in [2011,2014]:
 for month,z in x[x.next_date.dt.year>=2020].groupby(x.next_date.dt.to_period('M')):
  train=x[(x.next_date.dt.year>=start)&(x.next_date<month.start_time)]
  assert train.next_date.max()<=z.date.min()
  meta=z[['date','next_date','target_split','target_pct','A','ovi','near_high252']].copy()
  meta['start']=start
  for model,c in spec.items():
   b,sol=fit(train[c].to_numpy(),train.target_pct.to_numpy(),.05)
   meta[model]=z[c].to_numpy()@b
   all_coef.append(dict(start=start,month=str(month),n=len(train),model=model,solver=sol,**dict(zip(c,b))))
  all_pred.append(meta)
  if month.month==12: print(start,month,len(train),flush=True)
f=pd.concat(all_pred,ignore_index=True)
old=pd.read_csv(old_path,parse_dates=['next_date','date']).query('tau==.05')[['date','next_date','target_pct','HS','GARCH']]
f=f.merge(old,on=['date','next_date'],how='left',validate='many_to_one',suffixes=('','_old'))
assert np.allclose(f.target_pct,f.target_pct_old,rtol=0,atol=1e-10)
f=f.drop(columns='target_pct_old')
assert f[['HS','GARCH']].notna().all().all()
f.to_csv(P/'forecasts.csv',index=False);pd.DataFrame(all_coef).to_csv(P/'monthly_coefficients.csv',index=False)
def pin(y,q):
 u=y-q;return np.maximum(.05*u,-.95*u)
def hac(d,L=10):
 n=len(d);mean=d.mean();u=d-mean
 var=(u@u)/n+2*sum((1-l/(L+1))*(u[l:]@u[:-l])/n for l in range(1,min(L,n-1)+1))
 se=np.sqrt(max(var,0)/n);return mean,se,mean-1.96*se,mean+1.96*se,2*norm.sf(abs(mean/se)) if se else np.nan
def ll(n0,n1,p):
 return xlogy(n0,1-p)+xlogy(n1,p)
def tests(hit):
 n=len(hit);k=hit.sum()
 uc=max(0,2*(ll(n-k,k,k/n)-ll(n-k,k,.05)))
 a,b=hit[:-1],hit[1:];n00=((a==0)&(b==0)).sum();n01=((a==0)&(b==1)).sum();n10=((a==1)&(b==0)).sum();n11=((a==1)&(b==1)).sum()
 p=(n01+n11)/(n-1);p0=n01/(n00+n01) if n00+n01 else 0;p1=n11/(n10+n11) if n10+n11 else 0
 ind=max(0,2*(ll(n00,n01,p0)+ll(n10,n11,p1)-ll(n00+n10,n01+n11,p)))
 return k,chi2.sf(uc,1),chi2.sf(ind,1),chi2.sf(uc+ind,2)
scores=[];contrasts=[]
for (start,split),z in f.groupby(['start','target_split']):
 y=z.target_pct.to_numpy();loss={m:pin(y,z[m].to_numpy()) for m in list(spec)+['HS','GARCH']}
 for m,l in loss.items():
  k,puc,pind,pcc=tests(y<z[m].to_numpy())
  scores.append(dict(start=start,split=split,model=m,n=len(y),loss=l.mean(),improvement_vs_B_pct=100*(1-l.mean()/loss['B'].mean()),violations=k,violation_rate=k/len(y),kupiec_p=puc,independence_p=pind,conditional_coverage_p=pcc))
 for m,b in [('BA','B'),('BO','B'),('BAO','BO'),('BAO','BA'),('BAX','BAO'),('BAX','B'),('BAX','BO'),('BAX','GARCH')]:
  d,se,lo,hi,p=hac(loss[m]-loss[b])
  contrasts.append(dict(start=start,split=split,new=m,benchmark=b,delta=d,improvement_pct=-100*d/loss[b].mean(),hac_se=se,ci_low=lo,ci_high=hi,p=p))
pd.DataFrame(scores).to_csv(P/'scores.csv',index=False);pd.DataFrame(contrasts).to_csv(P/'comparisons.csv',index=False)
print(pd.DataFrame(scores).to_string(index=False),flush=True);print(pd.DataFrame(contrasts).to_string(index=False),flush=True)
