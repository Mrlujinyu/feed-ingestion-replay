"""Rebuild the synthetic event data, statistics and three measured figures."""
import csv
from pathlib import Path
import subprocess
import sys
from statistics import mean
root=Path(__file__).resolve().parent
src=root/'experiment'
(root/'paper').mkdir(exist_ok=True)
for name in ('replay','analyze','pages','page_plot','figures'):
    subprocess.run([sys.executable,str(src/(name+'.py'))],check=True,cwd=root)
def read(name):
    with (src/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
for name,n in [('original.csv',150),('runs.csv',4800),('sensitivity.csv',800),('page_runs.csv',3000)]:
    assert len(read(name))==n
rows=read('page_means.csv')
def metric(arm,k,t,key):
    row,=[r for r in rows if r['arm']==arm and int(r['cap'])==k and int(r['ttl'])==t]
    return float(row[key])
for k,expected in [(-1,99.83),(8,53.68)]:
    assert round(metric('guard',k,1800,'recall60'),2)==expected
    assert round(metric('guard',k,1800,'coverage'),2)==98.90
for key,target in [('coverage',-18.84),('recall60',37.19)]:
    assert round(metric('adaptive',4,60,key)-metric('adaptive',4,1800,key),2)==target
s=read('sensitivity.csv')
with (src/'sensitivity_means.csv').open('w',newline='') as f:
    keys=list(s[0])[1:]
    w=csv.writer(f)
    w.writerow(keys)
    for z in sorted({tuple(r[k] for k in keys[:3]) for r in s}):
        group=[r for r in s if tuple(r[k] for k in keys[:3])==z]
        assert len(group)==50
        w.writerow([*z,*[mean(float(r[k]) for r in group) for k in keys[3:]]])
sys.path.insert(0,str(src))
from replay import trace
with (src/'events.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['seed','burst','source_id','sequence','arrival_s','relevant','delay_s'])
    for seed in range(1,101):
        for burst in (False,True):
            for i,stream in enumerate(trace(seed,burst)):
                for j,(ts,y,d) in enumerate(stream):
                    w.writerow([seed,int(burst),i,j,ts,int(y),d])
print('PASS: archived replay, SQLite controls, run counts and headline contrasts.')
