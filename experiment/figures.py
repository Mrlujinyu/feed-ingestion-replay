from analyze import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
out=base.parent/'paper'
plt.rcParams.update({'font.size':8.3,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'axes.labelcolor':'#223442','text.color':'#172b3a','axes.spines.left':False,'axes.edgecolor':'#929ba2','ytick.major.size':0})
colors=['#646D78','#13775F','#24529A','#B64710']
fig,axs=plt.subplots(1,2,figsize=(7,2.15),layout='constrained',gridspec_kw={'width_ratios':[1.2,1]})
for ax in axs:
    ax.set_axisbelow(True);ax.grid(axis='y',color='#dce2e6',lw=.55)
for a,c,mark,name in zip(['guard','adaptive','static'],colors[1:],['s','o','^'],['Equal + wait','Adaptive','Rate prior']):
    v=g(a)[:,8:12]
    x=np.array([30,45,60,90])
    axs[0].plot(x,v.mean(0),color=c,marker=mark,ms=4,lw=1.25,label=name)
axs[0].set(xticks=x,xlabel='Deadline (s)',ylabel='On-time events (%)',ylim=(59,103))
axs[0].legend(frameon=False,fontsize=7.5,loc='lower right')
axs[0].set_title('(a)  Same eligible events',loc='left',fontsize=9)
ax=axs[1]
for a,c,mark in zip(['guard','adaptive','static'],colors[1:],['s','o','^']):
    v=g(a)
    ax.scatter(v[:,5],v[:,3],s=8,marker=mark,c=c,alpha=.34,edgecolors='none')
    ax.scatter(v[:,5].mean(),v[:,3].mean(),s=32,marker=mark,c=c,edgecolors='k',linewidths=.55)
ax.set(xlabel='Longest successful-read gap (s)',ylabel='P95 delay (s)',xticks=[80,100,120,140,160,180],xlim=(70,182))
ax.set_title('(b)  Paired seed averages',loc='left',fontsize=9)
fig.savefig(out/'tradeoff.pdf')
fig,ax=plt.subplots(figsize=(3.34,1.99),layout='constrained')
for y,arm,c in zip([3,2,1,0],arms[:4],colors):
    val=g(arm,240,'burst_429').mean(0)
    a,b=val[4:6]
    ax.plot([a,b],[y,y],lw=1.6,color=c)
    ax.scatter(b,y,c=c,s=24,zorder=4)
    ax.scatter(a,y,facecolors='white',edgecolors=c,s=13,zorder=5)
    ax.text(b*1.15,y,f'{b:.0f}',va='center',size=7.5)
ax.set_xscale('log')
ax.set(yticks=[0,1,2,3],yticklabels=['Rate prior','Adaptive','Equal + wait','Equal'],xlim=(32,3400),ylim=(-.52,3.52),xlabel='Maximum interval (s, log scale)')
ax.set_xticks([45,100,300,900,1800],labels=['45','100','300','900','1800'])
ax.grid(axis='x',color='#dae1e5',lw=.6)
ax.minorticks_off()
ax.set_axisbelow(True)
fig.savefig(out/'gaps.pdf')
