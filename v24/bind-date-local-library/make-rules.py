"""Independent Gregorian/business-day oracle for the synthetic invoice example.
Does not read the Bind graph, call its compiler, or infer rules from execution.
"""
from datetime import date,timedelta
from calendar import monthrange
from pathlib import Path
import sys
cases=[
 ('leap-holiday','2024-02-23',3,['2024-02-27'],None),
 ('month-clamp','2024-01-31',0,[],None),
 ('nonleap-clamp','2023-01-31',0,[],None),
 ('year-crossing','2023-12-29',3,['2024-01-01'],None),
 ('weekend-holiday','2024-03-02',1,['2024-03-04'],None),
 ('before-epoch','1969-12-29',3,[],None),
 ('iso-week-year','2021-01-01',0,[],None),
 ('century-1900','1900-02-27',2,[],None),
 ('century-2000','2000-02-27',2,[],None),
 ('max-terms','2024-06-03',60,[],None),
 ('duplicate-holiday','2024-02-23',3,['2024-02-27','2024-02-27'],'calendar'),
 ('invalid-issue','2023-02-29',3,[],'issued'),
 ('invalid-holiday','2024-02-23',3,['2024-02-30'],'holiday'),
 ('terms-negative','2024-02-23',-1,[],'terms'),
 ('terms-too-large','2024-02-23',61,[],'terms'),
 ('holiday-limit','2024-02-23',2,['2024-02-25']*17,'holiday_limit'),
]
def independent(issued,terms,holidays,error):
 if error:return {'case':'Error','value':error}
 start=date.fromisoformat(issued);due=start;holiday_set={date.fromisoformat(s)for s in holidays}
 for _ in range(terms):
  due+=timedelta(days=1)
  while due.weekday()>=5 or due in holiday_set:due+=timedelta(days=1)
 year=start.year+(start.month==12);month=start.month%12+1;cycle=date(year,month,min(start.day,monthrange(year,month)[1]));isoy,isow,isod=due.isocalendar()
 return {'case':'Ok','value':{'deadline':due.isoformat(),'next_cycle':cycle.isoformat(),'elapsed':(due-start).days,'iso_year':isoy,'iso_week':isow,'iso_weekday':isod}}
source=''.join(f'case({n!r}, issued={issued!r}, terms={t!r}, holidays={hol!r}, expected={independent(issued,t,hol,error)!r})\n'for n,issued,t,hol,error in cases)
p=Path(sys.argv[1]);p.write_text(source)
