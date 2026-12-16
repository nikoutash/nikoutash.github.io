"""Independent check of synthetic OP02 geometry, forecast dates and cost. Standard library only."""
import csv,json
from pathlib import Path
from datetime import date,timedelta
p=Path(__file__).resolve().parent
a=json.loads((p/'op02_assumptions.json').read_text())
rows=list(csv.DictReader((p/'op02_submittals.csv').open()))
d=lambda x:date.fromisoformat(x)
checks={}
checks['Scale points per foot']=a['drawing_points_per_ft']==432/a['room_width_ft']==18
checks['Conflict']=a['cabinet_x_start_ft']<=a['original_outlet_x_ft']<=a['cabinet_x_end_ft']
checks['Revised position']=a['revised_outlet_x_ft']>a['cabinet_x_end_ft']
checks['Displacement']=a['revised_outlet_x_ft']-a['original_outlet_x_ft']==5
checks['Approved count']=sum(r['Status']=='Approved' for r in rows)==2
variances={}
for r in rows:
    approval=d(r['Actual approval'] if r['Status']=='Approved' else r['Assumed approval'])
    arrival=approval+timedelta(days=int(r['Lead calendar days']))
    variances[r['ID']]=(arrival-d(r['Need by'])).days
    print(r['ID'],arrival,variances[r['ID']])
checks['Late count']=sum(v>0 for v in variances.values())==1
checks['SUB-02 delay']=variances['SUB-02']==2
checks['Pending change']=a['co_labor_hours']*a['co_labor_rate']+a['co_material']==420
finish=d('2027-01-18')+timedelta(days=variances['SUB-02']+3+2-1)
checks['Finish variance']=finish==d(a['forecast_finish']) and (finish-d(a['baseline_finish'])).days==2
for k,v in checks.items():print(k,'PASS' if v else 'FAIL')
assert all(checks.values())
print('OVERALL PASS',len(checks))
