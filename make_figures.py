from pathlib import Path
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
W=Path(__file__).parent; F=W/'figures'; F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Serif','font.size':10,'axes.labelsize':10,'axes.titlesize':11,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.7,'xtick.major.width':.7,'ytick.major.width':.7,'legend.fontsize':9,'figure.facecolor':'white','savefig.facecolor':'white'})
blue='#154764'; red='#a64e35'; gray='#6b6b6b'; teal='#367c79'
def save(fig,name):
    fig.savefig(F/(name+'.png'),dpi=330,bbox_inches='tight',pad_inches=.09); plt.close(fig)
d=pd.read_csv(Path(sys.argv[1]) if len(sys.argv)>1 else W/'data/master_with_ovi.csv')
x=d[d.ovi_valid.eq(1)].copy()
if len(x)!=3960: x=d.loc[d.ovi.notna()].copy()
assert len(x)==3960,len(x)
x['state']=np.select([x.near_high252.eq(1),x.break_high252.eq(1),x.near_low252.eq(1),x.break_low252.eq(1)],['Near high','High breakout','Near low','Low breakout'],default='Interior')
order=['Low breakout','Near low','Interior','Near high','High breakout']
groups=[x.loc[x.state.eq(k),'ovi'].to_numpy() for k in order]
assert list(map(len,groups))==[32,37,3026,502,363]
fig,ax=plt.subplots(figsize=(7.1,3.15))
box=ax.boxplot(groups,vert=True,whis=(5,95),showfliers=False,patch_artist=True,widths=.46,medianprops={'color':'#111','linewidth':1.3},whiskerprops={'color':gray},capprops={'color':gray})
for i,p in enumerate(box['boxes']):p.set_facecolor('#c9dce6' if i>=3 else '#e3e4e4');p.set_edgecolor(blue if i>=3 else gray)
ax.scatter(range(1,6),[np.mean(g) for g in groups],s=23,color=red,marker='D',zorder=4,label='Mean')
ax.axhline(0,ls='--',color=gray,lw=.8)
ax.set_xticks(range(1,6),[f'{k}\n(n={len(g):,})' for k,g in zip(order,groups)])
ax.set_ylabel('Log put-to-call volume ratio (OVI)')
ax.legend(handles=[Line2D([0],[0],marker='D',ls='',color=red,label='Mean'),Line2D([0],[0],color='#111',label='Median')],frameon=False,loc='upper right',ncol=2)
save(fig,'fig1_activity_states')
c=pd.read_csv(W/'association/contrasts.csv')
fig,axs=plt.subplots(1,2,figsize=(7.3,3.35),gridspec_kw={'width_ratios':[1.17,1]})
def error(ax,vals,low,high,y,color):
    ax.errorbar(vals,y,xerr=[vals-low,high-vals],fmt='o',markersize=4.3,color=color,ecolor=color,elinewidth=1.4,capsize=2.7)
mods=['primary','2014plus','winsor_1pct','primary_hac20','2011_2019','2020_2022','2023_2026']
labels=['Pooled','2014 onward','Winsorised (1%)','HAC lag 20','2011–2019','2020–2022','2023–2026']
sub=c[(c.contrast=='approach_minus4_to_minus1')&c.model.isin(mods)].set_index('model').loc[mods]
y=np.arange(len(mods))[::-1]
error(axs[0],sub.estimate,sub.low,sub.high,y,blue)
axs[0].axvline(0,ls='--',lw=.9,color=gray); axs[0].set_yticks(y,labels);axs[0].set_xlabel('Change in log ratio');axs[0].set_title('(a) Adjusted approach contrast',loc='left',fontweight='bold');axs[0].set_xlim(-.035,.20)
sub=c[(c.contrast=='approach_minus4_to_minus1')&c.model.isin(['log_put','log_call','primary'])].set_index('model').loc[['log_put','log_call','primary']]
y=np.array([2,1,0]); p=100*np.expm1(sub[['estimate','low','high']])
for j,col in enumerate([red,red,blue]):error(axs[1],p.estimate.iloc[[j]],p.low.iloc[[j]],p.high.iloc[[j]],y[[j]],col)
axs[1].axvline(0,ls='--',lw=.9,color=gray);axs[1].set_yticks(y,['Put volume','Call volume','Put/call ratio']);axs[1].set_xlabel('Fitted geometric change (%)');axs[1].set_title('(b) Volume decomposition',loc='left',fontweight='bold');axs[1].set_ylim(-.55,2.55);axs[1].set_xlim(-31,20)
fig.subplots_adjust(wspace=.63)
save(fig,'fig2_adjusted_contrasts')
s=pd.read_csv(W/'forecast/scores.csv')
v=s.query("start==2011"); models=['HS','GARCH','B','BA','BO','BAO','BAX']
labs=['Hist. sim.','Student-t GARCH','B','BA','BO','BAO','BAX']
fig,axs=plt.subplots(1,2,figsize=(7.25,3.45),gridspec_kw={'width_ratios':[1.2,1]})
te=v.query("split=='test'").set_index('model').loc[models]
va=v.query("split=='validation'").set_index('model').loc[models]
y=np.arange(len(mods))[::-1]
axs[0].scatter(va.improvement_vs_B_pct,y+.12,marker='s',color=gray,s=24,label='Validation')
axs[0].scatter(te.improvement_vs_B_pct,y-.12,marker='o',color=blue,s=30,label='Test')
axs[0].axvline(0,ls='--',color=gray,lw=.8)
axs[0].set_yticks(y,labs);axs[0].set_xlabel('Loss reduction vs. B (%)');axs[0].set_title('(a) Mean pinball loss',loc='left',fontweight='bold')
axs[0].legend(frameon=False,loc='lower left',fontsize=8)
axs[0].set_xlim(-14,2.5);axs[0].xaxis.set_major_locator(mticker.MaxNLocator(5))
axs[1].scatter(te.violation_rate*100,y,color=blue,s=30)
axs[1].axvline(5,ls='--',color=gray,lw=.8);axs[1].set_yticks(y,labs);axs[1].set_xlabel('Test violation rate (%)');axs[1].set_title('(b) VaR coverage',loc='left',fontweight='bold');axs[1].set_xlim(1.5,6.5)
fig.subplots_adjust(wspace=.65);save(fig,'fig3_forecast_comparison')
u=pd.read_csv(W/'h3/upper_bounds.csv').query("reduced=='BO' and full=='BAX' and hac_lag==10")
fig,ax=plt.subplots(figsize=(7.1,3.65))
rows=[(2011,'validation'),(2011,'test'),(2014,'validation'),(2014,'test')]
for j,(start,split) in enumerate(rows):
    for subgroup,dy,col,m in [('all',.13,blue,'o'),('near_high',-.13,red,'s')]:
        q=u.query('start==@start and split==@split and subgroup==@subgroup').iloc[0]; y=3-j+dy
        ax.plot([q.observed_relative_loss_pct,q.upper95_relative_loss_pct],[y,y],color=col,lw=1.4)
        ax.scatter(q.observed_relative_loss_pct,y,color=col,marker=m,s=29,zorder=3)
        ax.plot([q.upper95_relative_loss_pct]*2,[y-.065,y+.065],color=col,lw=1.4)
ax.axvline(0,ls=':',color=gray,lw=.9);ax.axvline(1,ls='--',color='#111',lw=1.1)
ax.set_yticks([3,2,1,0],['2011 start: validation','2011 start: test','2014 start: validation','2014 start: test'])
ax.set_xlabel('Relative mean loss of BO vs. BAX (%)')
ax.set_xlim(-2.5,3.35);ax.set_ylim(-.55,3.55)
ax.legend(handles=[Line2D([0],[0],color=blue,marker='o',label='All dates'),Line2D([0],[0],color=red,marker='s',label='Near-high dates'),Line2D([0],[0],color='#111',ls='--',label='1% tolerance')],loc='upper center',bbox_to_anchor=(.5,-.20),ncol=3,frameon=False)
save(fig,'fig4_noninferiority')
print('Figures created',[(f.name,f.stat().st_size) for f in F.glob('*.png')])
