"""Local event-time replay, with an in-memory SQLite relation for each trace."""
from replay import trace, replay, ROOT, H
from itertools import product
from collections import defaultdict
import csv,sqlite3,statistics,sys
from pathlib import Path

Q="""SELECT seq,ts,mark,delay FROM events
WHERE src=? AND seq>? AND ts>=? AND ts<=?
ORDER BY seq LIMIT ?"""
def run():
    print(sys.version,sqlite3.sqlite_version)
    rows=[]
    for seed in range(51,101):
        streams=trace(seed,True)
        db=sqlite3.connect(':memory:')
        db.execute('CREATE TABLE events(src INTEGER,seq INTEGER,ts REAL,mark INTEGER,delay REAL,PRIMARY KEY(src,seq)) WITHOUT ROWID')
        db.executemany('INSERT INTO events VALUES (?,?,?,?,?)',((i,k,*v) for i,s in enumerate(streams) for k,v in enumerate(s)))
        for arm in ['fixed','guard','adaptive','static']:
            expected=replay(streams,240,arm,5)
            for cap,ttl in product([-1,2,4,8,16],[H,60,120]):
                cursor=[-1]*6
                seen=set()
                reads=partial=0
                def reader(i,t):
                    nonlocal reads,partial
                    reads+=1
                    records=db.execute(Q,(i,cursor[i],t-ttl,t,cap)).fetchall()
                    if records:
                        cursor[i]=records[-1][0]
                        if db.execute('SELECT 1 FROM events WHERE src=? AND seq>? AND ts<=? LIMIT 1',(i,cursor[i],t)).fetchone():
                            partial+=1
                    for seq,ts,mark,delay in records:
                        assert (i,seq) not in seen and t-ttl<=ts<=t
                        seen.add((i,seq))
                    return [r[1:] for r in records]
                m=replay(streams,240,arm,5,reader=reader)
                if cap==-1 and ttl==H: assert m==expected
                expired=sum(1 for i,s in enumerate(streams) for k,(t,p,d) in enumerate(s) if p and (i,k) not in seen and t<H-ttl)
                pending=m['leaks']-m['leaks_discovered']-expired
                assert pending>=0 and reads+m['wasted_429_requests']==m['requests_used']
                rows.append(dict(seed=seed,arm=arm,cap=cap,ttl=ttl,partial_pct=100*partial/reads,expired=expired,pending=pending,**m))
        db.close()
    for file,records in [('page_runs.csv',rows)]:
        with (ROOT/file).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=records[0]);w.writeheader();w.writerows(records)
    print(len(rows),'SQLite runs, 200 equivalence checks passed')
    groups=defaultdict(list)
    for row in rows:groups[row['arm'],row['cap'],row['ttl']].append(row)
    summary=[]
    for (arm,cap,ttl),events in groups.items():
        summary.append(dict(arm=arm,cap=cap,ttl=ttl,**{k:statistics.mean(e[k] for e in events) for k in list(events[0])[4:]}))
    with (ROOT/'page_means.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=summary[0]);w.writeheader();w.writerows(summary)
if __name__=='__main__':run()
