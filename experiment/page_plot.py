"""Generate the bounded-read plot and paired intervals."""
import csv
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'page_runs.csv').open()))
def values(arm,cap,ttl,metric):
    d={int(r['seed']):float(r[metric]) for r in rows if (r['arm'],int(r['cap']),int(r['ttl']))==(arm,cap,ttl)}
    assert len(d)==50
    return np.array([d[i] for i in range(51,101)])
idx=np.random.default_rng(2026).integers(0,50,(10000,50))
def difference(a,b):
    delta=a-b
    return [delta.mean(),*np.quantile(delta[idx].mean(axis=1),[.025,.975])]
with (root/'page_contrasts.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['arm','metric','cap_A','ttl_A','cap_B','ttl_B','mean_difference','lower','upper'])
    for arm in ['guard','adaptive','static']:
        for metric in ['coverage','recall60','p95_latency_s','partial_pct']:
            for a,b in [((8,1800),(-1,1800)),((4,60),(4,1800)),((4,120),(4,1800))]:
                line=[arm,metric,*a,*b,*difference(values(arm,*a,metric),values(arm,*b,metric))]
                w.writerow(line)
                if (a==(8,1800) and arm=='guard') or (a==(4,60) and arm=='adaptive'):print(line[:6],np.round(line[6:],3))
plt.rcParams.update({'font.size':8.5,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(7.04,2.24),layout='constrained',sharey=True)
caps=[2,4,8,16,-1]
for ax,arm,title in zip(axes,['guard','adaptive','static'],['Equal + wait','Adaptive','Rate prior']):
    for metric,ttl,col,mark,style,label in [('coverage',1800,'#1e4b84','o','-','Coverage, full retention'),('recall60',1800,'#b44317','^','-','On time, full retention'),('coverage',60,'#1e4b84','s','--','Coverage, 60 s retention'),('recall60',60,'#b44317','x','--','On time, 60 s retention')]:
        y=[values(arm,c,ttl,metric).mean() for c in caps]
        ax.plot(range(5),y,color=col,marker=mark,ms=4,lw=1.2,ls=style,label=label)
    ax.set(xticks=range(5),xticklabels=['2','4','8','16','All'],yticks=[20,40,60,80,100],ylim=(17,105),xlabel='Rows per read')
    ax.set_title(title,fontsize=9.5)
    ax.grid(axis='y',color='#d7dfe6',lw=.5)
axes[0].set_ylabel('Relevant events (%)')
axes[1].legend(loc='lower right',fontsize=6.4,frameon=False,handlelength=2.2)
fig.savefig(root.parent/'paper'/'pages.pdf')
