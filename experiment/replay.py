"""Offline synthetic queues. No external services or input beyond original.csv."""
from pathlib import Path
import math, random, csv, statistics
from itertools import product
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
H=1800
rates=[3.2,1.8,2.1,.9,.25,.30]
probs=[.34,.30,.25,.20,.08,.12]
low=[10,15,12,25,40,30]
high=[300,360,300,450,600,600]
scenes=['steady','burst','burst_429']
def trace(seed,burst):
    rng=random.Random(seed)
    streams=[[] for _ in rates]
    for i,rate in enumerate(rates):
        t=0.
        def active(t):return burst and i==0 and .18*H<=t<=.58*H
        while t<H:
            t+=rng.expovariate(rate/60*(4.2 if active(t) else 1))
            if t>=H:break
            positive=rng.random()<probs[i]*(1.35 if active(t) else 1)
            delay=round(rng.uniform(.9,2.8),2)
            rng.uniform(.4,1.4) # preserve generator sequence
            streams[i].append((round(t,2),positive,delay))
    return streams

def replay(streams,budget,policy,limit,renew=True,reader=None):
    clock=[2.*(j+1) for j in range(6)]
    prev=[0.]*6
    success=prev.copy()
    penalty=prev.copy()
    learned=prev.copy()
    U=[.55 if r>=1.5 else .18 for r in rates]
    Y=[.4 if p>=.25 else .12 for p in probs]
    if policy=='cold': U,Y=[.25]*6,[.15]*6
    k=[0]*6
    lag=[]
    cool=used=reject=gap=sgap=0
    total=sum(p for s in streams for t,p,d in s)
    windows=[30,45,60,90]
    denom=[sum(p and t<=H-90 for s in streams for t,p,d in s) for w in windows]
    timely=[0]*len(windows)
    # Prespecified queue-rate reference: static periodic rates proportional
    # to sqrt(base marked arrival rate), clipped at minimum intervals.
    sw=[math.sqrt(r*p) for r,p in zip(rates,probs)]
    floors=[3600/m for m in high]
    extra=budget*2-sum(floors)
    assert extra>=0
    while used<budget:
        i=min(range(6),key=clock.__getitem__)
        t=clock[i]
        if t>H:break
        used+=1
        pause=t-prev[i]
        gap=max(gap,pause)
        failed=i==limit and (t<cool or (success[i]>0 and t-(prev[i] if renew else success[i])<95))
        prev[i]=t
        updates=marks=0
        if failed:
            reject+=1
            if renew or t>=cool: cool=t+75
            learned[i]=100
        else:
            sgap=max(sgap,t-success[i])
            success[i]=t
            if reader is None:
                start=k[i]
                while k[i]<len(streams[i]) and streams[i][k[i]][0]<=t:
                    k[i]+=1
                batch=streams[i][start:k[i]]
            else:
                batch=reader(i,t)
            for arrival,p,d in batch:
                updates+=1
                if p:
                    marks+=1
                    wait=max(.2,t-arrival)+d
                    lag.append(wait)
                    for j,w in enumerate(windows):
                        timely[j]+=int(arrival<=H-90 and wait<=w)
        if policy in ('fixed','guard'):
            step=6*H/budget
        elif policy=='static':
            step=max(low[i],H*sum(sw)/(budget*sw[i]))
        else:
            U[i]=.35*min(1.,updates/6)+.65*U[i]
            Y[i]=.35*min(1.,marks/1.5)+.65*Y[i]
            penalty[i]=min(1.,penalty[i]+.60) if failed else penalty[i]*.60
            weights=[]
            for j in range(6):
                age=min(1.1,(t-success[j])/high[j])
                raw=.38*U[j]+(.34*Y[j] if policy!='noY' else 0)+(.28*age if policy!='noAge' else 0)-.45*penalty[j]
                weights.append(math.sqrt(round(max(.05,min(1.50,raw)),4))/(1+2.4*penalty[j]))
            mix=0 if policy=='noMix' else .35
            share=mix/6+(1-mix)*weights[i]/sum(weights)
            step=max(low[i],math.ceil(3600/(floors[i]+extra*share)))
        clock[i]=t+max(step,learned[i] if policy!='fixed' else 0)
    lag.sort()
    def pct(q):
        pos=(len(lag)-1)*q
        left=math.floor(pos)
        f=pos-left
        return round(lag[left]*(1-f)+lag[math.ceil(pos)]*f,2)
    return dict(requests_used=used,leaks_discovered=len(lag),findings_per_1k_requests=round(len(lag)/used*1000,2),
        p50_latency_s=pct(.50),p95_latency_s=pct(.95),max_unchecked_gap_s=round(max(gap,H-min(prev)),1),
        wasted_429_requests=reject,success_gap=max(sgap,H-min(success)),leaks=total,
        coverage=100*len(lag)/total,**{'recall'+str(w):100*n/d for w,n,d in zip(windows,timely,denom)})
def main():
    with (ROOT/'original.csv').open(encoding='utf-8-sig') as f:
        old={(r['scenario'],int(r['seed'])):r for r in csv.DictReader(f)}
    rows=[]
    for scenario,seed in product(scenes,range(1,101)):
        s=trace(seed,scenario!='steady')
        for B in ([240] if seed<=50 else [120,240,360]):
            for arm in ['fixed','guard','adaptive','static','cold','noY','noAge','noMix']:
                m=replay(s,B,arm,5 if scenario=='burst_429' else -1)
                if seed<=50 and arm in ('fixed','adaptive'):
                    r=old[scenario,seed]
                    for k,v in m.items():
                        col='leaks' if k=='leaks' else arm+'_'+k
                        if col in r:assert float(r[col])==v,(scenario,seed,k,v,r[col])
                rows.append(dict(scenario=scenario,seed=seed,budget=B,arm=arm,**m))
    with (ROOT/'runs.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    with (ROOT/'sensitivity.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['seed','limit','renew','arm',*m])
        for seed in range(51,101):
            s=trace(seed,True)
            for i,renew,arm in product((0,5),(True,False),('fixed','guard','adaptive','static')):
                result=replay(s,240,arm,i,renew)
                w.writerow([seed,i,renew,arm,*result.values()])
    print(len(rows),'runs, 300 original arms matched')
if __name__=='__main__':main()
