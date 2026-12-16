import csv, random, math, datetime
from pathlib import Path
P=Path(__file__).resolve().parent
rng=random.Random(4104)
rows=[]
for w in range(1,13):
 for d in range(7):
  for s in range(20):
   shape=0.55+0.55*math.exp(-((s-5)/4)**2)+0.38*math.exp(-((s-13)/4)**2)
   trend=1+0.018*(w-1)
   offered=max(1,round(92*shape*[1.22,1.09,1.02,1,0.92,0.66,0.58][d]*trend*(1+0.10*math.sin(w/2))+rng.gauss(0,7)))
   talk=max(160,round(250+18*math.sin(s/5)+rng.gauss(0,12)))
   acw=max(20,round(45+rng.gauss(0,5)))
   agents=18 if d<5 else 12
   capacity=agents*1800*.75*.85/(talk+acw)
   abandoned=min(offered,max(0,round(max(0,offered-capacity)*.65+rng.uniform(0,3))))
   date=datetime.date(2026,8,3)+datetime.timedelta(days=(w-1)*7+d)
   rows.append([w,date.isoformat(),d+1,s+1,f"{8+s//2:02d}:{30*(s%2):02d}",offered,offered-abandoned,abandoned,talk,acw,agents])
with (P/'an04_intervals.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['week','date','weekday','slot','start','offered','answered','abandoned','talk_seconds','acw_seconds','scheduled_agents']);writer.writerows(rows)
