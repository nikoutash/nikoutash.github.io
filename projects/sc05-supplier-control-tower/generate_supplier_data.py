from pathlib import Path
import csv, random, math, json
from collections import Counter
P=Path(__file__).resolve().parent
# fixed assumptions set before generation
A={'horizon_days':10,'otif_red':.90,'otif_green':.95,'dos_red':3,'dos_green':7,'late_red':7,'expedite_per_unit':4,'backup_per_unit':2.5,'expedite_capacity':30,'backup_capacity':35,'priority_share':0.6,'cost_scale':100}
r=random.Random(20261207)
sup=[]; rows=[]
for i in range(30):
 n=r.randint(20,60); good=n-r.randint(0,10); sup.append([f'S{i+1:02}',r.randint(7,35),n,good])
for i in range(200):
 s=sup[i%30]; daily=r.randint(5,30); stock=r.randint(0, daily*12); qty=r.randint(30,300); cost=r.randint(5,60); late=r.randint(-10,15); crit=r.randint(1,5); backup=r.randint(0,1); hist=r.randint(0,5)
 rows.append([f'P{i+1:03}',s[0],daily,stock,qty,cost,late,crit,backup,hist])
def write(name,header,data):
 with (P/name).open('w',newline='') as f: w=csv.writer(f);w.writerow(header);w.writerows(data)
write('sc05_suppliers.csv',['supplier','lead_days','due_lines','otif_lines'],sup)
write('sc05_skus.csv',['sku','supplier','daily_demand','on_hand','open_qty','unit_cost','days_late','criticality','backup_available','historical_stockout_days'],rows)
(P/'sc05_assumptions.json').write_text(json.dumps(A,indent=2))
