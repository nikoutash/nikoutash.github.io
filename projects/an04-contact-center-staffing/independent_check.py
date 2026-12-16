import csv, math, statistics as st
from pathlib import Path
P=Path(__file__).resolve().parent
rows=list(csv.DictReader((P/'an04_intervals.csv').open()))
for r in rows:
 for k in ['week','weekday','slot','offered','answered','abandoned','talk_seconds','acw_seconds','scheduled_agents']:r[k]=int(r[k])
train=[r for r in rows if r['week']<=10]; test=[r for r in rows if r['week']>10]
shrink=.25; occupancy=.85; duration=.5
# Same weekday and slot average, training weeks only. AHT includes ACW, weighted by answered contacts.
aht=sum(r['answered']*(r['talk_seconds']+r['acw_seconds']) for r in train)/sum(r['answered'] for r in train)
profiles={(d,s):st.mean(r['offered'] for r in train if r['weekday']==d and r['slot']==s) for d in range(1,8) for s in range(1,21)}
flat=st.mean(r['offered'] for r in train)
out=[]
for r in test:
 f=profiles[r['weekday'],r['slot']]; actual=r['offered']; workload=actual*(r['talk_seconds']+r['acw_seconds'])/3600
 need=math.ceil(f*aht/3600/(duration*(1-shrink)*occupancy)); actual_need=math.ceil(workload/(duration*(1-shrink)*occupancy)); baseline=r['scheduled_agents']
 out.append(dict(**r,forecast=f,flat=flat,workload=workload,need=need,actual_need=actual_need,baseline=baseline,base_short=max(0,actual_need-baseline),plan_short=max(0,actual_need-need),base_excess=max(0,baseline-actual_need),plan_excess=max(0,need-actual_need)))
def wape(k):return sum(abs(r[k]-r['offered']) for r in out)/sum(r['offered'] for r in out)
metrics=dict(flat_wape=wape('flat'),profile_wape=wape('forecast'),bias=sum(r['forecast']-r['offered'] for r in out)/sum(r['offered'] for r in out),aht=aht,base_under=sum(r['base_short']>0 for r in out),plan_under=sum(r['plan_short']>0 for r in out),base_short_hours=sum(r['base_short'] for r in out)*.5,plan_short_hours=sum(r['plan_short'] for r in out)*.5,base_excess_hours=sum(r['base_excess'] for r in out)*.5,plan_excess_hours=sum(r['plan_excess'] for r in out)*.5,base_hours=sum(r['baseline'] for r in out)*.5,plan_hours=sum(r['need'] for r in out)*.5)
assert len(rows)==1680 and len(train)==1400 and len(test)==280
assert all(r['offered']==r['answered']+r['abandoned'] for r in rows)
assert all(r['need']>=0 and r['actual_need']>=0 for r in out)
assert abs(out[0]['workload']-test[0]['offered']*(test[0]['talk_seconds']+test[0]['acw_seconds'])/3600)<1e-10
if __name__=='__main__':
 print('PASS: row counts, contact reconciliation, staffing bounds, workload hand check')
 for k,v in metrics.items():print(k,round(v,4))
