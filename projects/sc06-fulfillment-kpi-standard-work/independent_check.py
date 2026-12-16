"""Independent standard-library recalculation; run beside the CSVs and JSON."""
import csv,json,math
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent
A=json.loads((P/'sc06_assumptions.json').read_text())
with (P/'sc06_daily_raw.csv').open() as f:
    rows=[{k:(v if k=='date' else float(v)) for k,v in x.items()} for x in csv.DictReader(f)]
with (P/'sc06_cycle_count_log.csv').open() as f: events=list(csv.DictReader(f))
counts=Counter(e['date'] for e in events)
def kpi(r):
    return dict(plph=r['lines_picked']/r['direct_labor_hours'],accuracy=1-r['pick_error_lines']/r['lines_picked'],cycle=r['order_elapsed_minutes']/r['orders_timed'],dock=r['dock_elapsed_minutes']/r['receipts_timed'],fill=r['orders_complete']/r['orders_due'],cost=r['direct_labor_hours']*A['hourly_labor_cost']/r['orders_shipped'],late=r['late_dispatches']/r['orders_shipped'],cycle_errors=counts[r['date']])
R=rows[-1]; K=kpi(R); mismatch=[r['date'] for r in rows if r['cycle_errors_recorded']!=counts[r['date']]]
def scenario(growth,extra):
    demand=math.ceil(R['lines_picked']*(1+growth)); hours=R['direct_labor_hours']+extra
    cap=math.floor(K['plph']*hours+1e-9); served=min(demand,cap)
    return dict(demand=demand,hours=hours,capacity=cap,served=served,backlog=demand-served,service=served/demand,plph=served/hours,cost=hours*A['hourly_labor_cost'],cost_per_line=hours*A['hourly_labor_cost']/served)
S=[scenario(0,0),scenario(A['growth'],0),scenario(A['growth'],A['extra_direct_labor_hours'])]
if __name__=='__main__':
    assert len(rows)==20 and len({r['date'] for r in rows})==20
    assert len({e['event_id'] for e in events})==len(events)
    assert all(0<=r['orders_complete']<=r['orders_shipped']<=r['orders_due'] and 0<=r['pick_error_lines']<=r['lines_picked']<=r['units_picked'] and 0<=r['late_dispatches']<=r['orders_shipped'] and r['direct_labor_hours']>0 and r['orders_timed']==r['orders_shipped'] and r['receipts_timed']>0 for r in rows)
    assert mismatch==['2023-10-24'] and R['cycle_errors_recorded']==12 and K['cycle_errors']==10
    assert all(s['served']+s['backlog']==s['demand'] and s['served']<=s['capacity'] for s in S)
    assert abs(K['plph']-4120/42.5)<1e-9 and abs(K['fill']-843/857)<1e-9
    print('Latest day:', K); print('Scenarios:', S); print('Injected discrepancy:',mismatch); print('All independent assertions passed.')
