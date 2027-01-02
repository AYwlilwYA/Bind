#!/usr/bin/env python3
"""Independent predetermined synthetic delivery plan cases, not a Bind parser."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import posixpath,re,sys
UTC=timezone.utc
EPOCH=datetime(1970,1,1,tzinfo=UTC)
stamp_re=re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})\Z")
ttl_re=re.compile(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)(?:\.(\d{1,9}))?S)?)?\Z")

def positive(child,stamp,ttl):
    # All successful paths are independently specified portable lexical cases;
    # do not inspect actual files or use the Bind path implementation.
    path=posixpath.normpath(posixpath.join("delivery",child))
    assert path.startswith("delivery/") and not child.endswith("/")
    m=stamp_re.fullmatch(stamp); assert m
    base=datetime.fromisoformat(m[1]+m[3]).astimezone(UTC)
    ns=int((m[2]or"").ljust(9,"0"))
    delta=base-EPOCH;sec=delta.days*86400+delta.seconds
    t=ttl_re.fullmatch(ttl); assert t
    sec_d=sum(int(t[i]or"0")*mul for i,mul in ((1,86400),(2,3600),(3,60),(4,1)))
    ns_d=int((t[5]or"").ljust(9,"0"))
    assert (1,0)<=(sec_d,ns_d)<=(259200,0)
    extra,out_ns=divmod(ns+ns_d,1_000_000_000);out_sec=sec+sec_d+extra
    when=EPOCH+timedelta(seconds=out_sec)
    text=f"{when.year:04d}-{when.month:02d}-{when.day:02d}T{when.hour:02d}:{when.minute:02d}:{when.second:02d}"
    if out_ns:text+="."+f"{out_ns:09d}".rstrip("0")
    return {"case":"Ok","value":{"path":path,"deadline_utc":text+"Z","deadline_seconds":out_sec,"deadline_nanos":out_ns}}

# The error categories are part of this independent synthetic business
# agreement. They are fixed ahead of execution; no output-derived expectation.
fixtures=[
 ("normal_export","reports/day.csv","2027-01-02T10:00:00+08:00","PT2H",None),
 ("leap_day","sales/./leap.json","2024-02-28T23:30:00+05:30","PT1H30M",None),
 ("year_cross","a/b/../year.txt","2025-12-31T23:30:00-04:00","PT2H",None),
 ("one_second","done.csv","2024-02-29T23:59:59Z","PT1S",None),
 ("three_days","report.json","2024-02-01T00:00:00Z","P3D",None),
 ("nano_carry","nano.json","2024-01-01T00:00:00.999999999Z","PT1.000000001S",None),
 ("nano_precision","precise.json","2027-01-02T10:00:00.123456789+08:00","PT1.000000001S",None),
 ("epoch_negative","historic.txt","1969-12-31T23:59:58Z","PT1S",None),
 ("day_mixed","memos/day.txt","2024-06-01T01:00:00-03:00","P1DT2H3M4.5S",None),
 ("large_offset","offset.txt","2027-01-02T00:30:00+14:00","PT1H",None),
 ("relative_escape","../secret","2027-01-02T00:00:00Z","PT1H","PathInvalid"),
 ("nested_escape","a/../../secret","2027-01-02T00:00:00Z","PT1H","PathInvalid"),
 ("rooted_path","/absolute.csv","2027-01-02T00:00:00Z","PT1H","PathInvalid"),
 ("drive_path","C:\\private.csv","2027-01-02T00:00:00Z","PT1H","PathInvalid"),
 ("reserved_name","CON.txt","2027-01-02T00:00:00Z","PT1H","PathInvalid"),
 ("directory_required","reports/","2027-01-02T00:00:00Z","PT1H","FileRequired"),
 ("zero_ttl","report.csv","2027-01-02T00:00:00Z","PT0S","TTLPolicy"),
 ("less_than_second","report.csv","2027-01-02T00:00:00Z","PT0.999999999S","TTLPolicy"),
 ("over_three_days","report.csv","2027-01-02T00:00:00Z","P3DT0.000000001S","TTLPolicy"),
 ("unsupported_month","report.csv","2027-01-02T00:00:00Z","P1M","DurationInvalid"),
 ("invalid_date","report.csv","2024-02-30T00:00:00Z","PT1H","TimestampInvalid"),
 ("unknown_offset","report.csv","2027-01-02T00:00:00-00:00","PT1H","TimestampInvalid"),
 ("overflow_deadline","report.csv","9999-12-31T23:59:59Z","PT1S","DeadlineRange"),
]
with Path(sys.argv[1]).open("x",encoding="utf-8") as f:
    for name,child,stamp,ttl,error in fixtures:
        expected={"case":"Error","value":error} if error else positive(child,stamp,ttl)
        f.write("case("+repr(name)+", child="+repr(child)+", created_at="+repr(stamp)+", ttl="+repr(ttl)+", expected="+repr(expected)+")\n")
