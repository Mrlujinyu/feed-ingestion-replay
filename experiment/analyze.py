from pathlib import Path
import csv,numpy as np
from collections import defaultdict
base=Path(__file__).resolve().parent
fields='requests_used leaks_discovered findings_per_1k_requests p95_latency_s max_unchecked_gap_s success_gap wasted_429_requests coverage recall30 recall45 recall60 recall90'.split()
d=defaultdict(list)
with (base/'runs.csv').open() as f:
    for r in csv.DictReader(f):
        key=(int(r['seed'])<=50,int(r['budget']),r['scenario'],r['arm'])
        d[key].append([float(r[x]) for x in fields])
d={k:np.array(v) for k,v in d.items()}
scenes=['steady','burst','burst_429']
arms='fixed guard adaptive static cold noY noAge noMix'.split()
def g(a,b=240,s='all',orig=False):
    return np.mean([d[orig,b,z,a] for z in scenes],0) if s=='all' else d[orig,b,s,a]
idx=np.random.default_rng(2026).integers(0,50,(10000,50))
def ci(x):
    return np.array([x.mean(),*np.quantile(x[idx].mean(1),[.025,.975])])
if __name__=='__main__':
    with (base/'results.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['original','B','scenario','arm','metric','mean','A-minus-arm','lower','upper'])
        for o in (True,False):
            for b in ([240] if o else [120,240,360]):
                for s in scenes+['all']:
                    for a in arms:
                        v=g(a,b,s,o);delta=g('adaptive',b,s,o)-v
                        for j,name in enumerate(fields):
                            w.writerow([o,b,s,a,name,v[:,j].mean(),*ci(delta[:,j])])
    for o,b,s in [(True,240,'burst_429'),(True,240,'all'),(False,240,'all'),(False,120,'all'),(False,360,'all')]:
        print(o,b,s)
        for a in (arms if not o and b==240 else arms[:4]):
            print(a,*g(a,b,s,o).mean(0).round(2))
    for a in ['guard','static']:
        for j in [2,3,5,8,9,10]:
            print(a,fields[j],ci((g('adaptive')-g(a))[:,j]).round(3))
