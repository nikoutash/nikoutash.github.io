"""Recreate the fictional daily inputs and separate cycle-count exception log.
The final day adapts the supplied AI draft; all other days and elapsed-time totals are synthetic.
"""
from pathlib import Path
import csv, random, datetime
HERE=Path(__file__).resolve().parent
FIELDS=['date','orders_due','orders_shipped','orders_complete','lines_picked','units_picked','direct_labor_hours','pick_error_lines','order_elapsed_minutes','orders_timed','dock_elapsed_minutes','receipts_timed','cycle_errors_recorded','damaged_units','late_dispatches','near_misses']
def generate():
    rng=random.Random(606); rows=[]; log=[]
    for i in range(20):
        date=(datetime.date(2023,10,5)+datetime.timedelta(days=i)).isoformat()
        shipped=rng.randint(690,920); due=shipped+rng.randint(3,18); complete=shipped-rng.randint(2,12)
        lines=round(shipped*rng.uniform(4.4,5.2)); units=round(lines*rng.uniform(1.35,1.7)); hours=round(lines/rng.uniform(85,108),1)
        err=rng.randint(1,9); receipts=rng.randint(28,55); count=rng.randint(2,12)
        row=[date,due,shipped,complete,lines,units,hours,err,round(shipped*rng.uniform(30,48)),shipped,round(receipts*rng.uniform(13,27)),receipts,count,rng.randint(1,8),rng.randint(8,35),rng.randint(0,1)]
        if i==19:
            # 7 unshipped and 7 partially shipped; 10 independently logged count exceptions, not 12.
            row=[date,857,850,843,4120,6240,42.5,3,32640,850,880,40,12,5,23,1]; count=10
        rows.append(row)
        for n in range(count): log.append([date,f'CC-{i+1:02d}-{n+1:02d}','Simulated count variance'])
    for name,head,data in [('sc06_daily_raw.csv',FIELDS,rows),('sc06_cycle_count_log.csv',['date','event_id','event_type'],log)]:
        with (HERE/name).open('w',newline='') as f: w=csv.writer(f);w.writerow(head);w.writerows(data)
    return rows,log
if __name__=='__main__': generate()
