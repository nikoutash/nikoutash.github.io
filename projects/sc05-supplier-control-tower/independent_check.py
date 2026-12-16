"""Reproduce SC05 risk classifications, ranking and mitigation calculations from raw data."""
import csv,json,math
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
a=json.loads((P/'sc05_assumptions.json').read_text())
s=list(csv.DictReader((P/'sc05_suppliers.csv').open())); x=list(csv.DictReader((P/'sc05_skus.csv').open()))
assert len({v['supplier'] for v in s})==30 and len({v['sku'] for v in x})==200
assert all(v['supplier'] in {u['supplier'] for u in s} for v in x)
otif=sum(int(v['otif_lines']) for v in s)/sum(int(v['due_lines']) for v in s)
metrics=[]
for v in x:
 d,h,q,c,l,k,b=[int(v[f]) for f in ('daily_demand','on_hand','open_qty','unit_cost','days_late','criticality','backup_available')]
 dos=h/d; gap=max(0,d*a['horizon_days']-h); cost=min(gap,q,a['expedite_capacity'])*a['expedite_per_unit']
 status='Red' if dos<a['dos_red'] or l>=a['late_red'] else 'Amber' if dos<a['dos_green'] or l>0 else 'Green'
 metrics.append(dict(sku=v['sku'],supplier=v['supplier'],d=d,h=h,q=q,l=l,b=b,gap=gap,dos=dos,past_due=q*c if l>0 else 0,status=status,score=gap*k*(2-b)/(1+cost/a['cost_scale'])))
counts=Counter(v['status'] for v in metrics); past=sum(v['past_due'] for v in metrics)
rank=sorted(metrics,key=lambda v:(-v['score'],v['sku']))
v=next(v for v in rank if v['l']>0 and v['b'] and v['gap']>0)
D=v['d']*a['horizon_days']; H=math.ceil(D*a['priority_share']); L=D-H
sc=[]
for name,n,rate,priority in [('Baseline',0,0,False),('Expedite',min(v['q'],a['expedite_capacity'],v['gap']),a['expedite_per_unit'],False),('Backup split',min(v['q'],a['backup_capacity'],v['gap']),a['backup_per_unit'],False),('Priority allocation',0,0,True)]:
 available=v['h']+n; fill=min(available,D); hi=min(H,fill) if priority else math.floor(fill*H/D); lo=fill-hi; end=available-fill
 assert hi<=H and lo<=L and hi+lo+end==available and end>=0 and v['q']-n>=0
 sc.append(dict(name=name,added=n,cost=n*rate,high=hi,low=lo,end=end,fill=fill/D,priority_fill=hi/H,remaining_po=v['q']-n))
assert counts=={'Red':94,'Amber':73,'Green':33} and past==612948 and v['sku']=='P050'
assert abs(otif-0.8800940438871473)<1e-12
assert [t['added'] for t in sc]==[0,30,35,0]
if __name__=='__main__':
 print('OTIF:',otif,'past due:',past,'risk:',dict(counts),'selected:',v); print('Top 10:',[(v['sku'],round(v['score'],2)) for v in rank[:10]]); print(json.dumps(sc,indent=2)); print('PASS: inventory conservation, PO balance and demand caps')
