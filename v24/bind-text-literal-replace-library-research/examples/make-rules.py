#!/usr/bin/env python3
"""Independent synthetic label rules: standard Python str.find/replace as reference."""
from pathlib import Path
import sys

def error(kind,at,actual,limit):
    return {"case":"Error","value":{"kind":kind,"at":at,"actual":actual,"limit":limit}}

def oracle(rows,label,marker,max_matches,max_output_scalars):
    idx={}
    if len(rows)>1024: return error("RuleIndex",-1,-1,-1)
    for i,row in enumerate(rows):
        key=row["key"]
        if len(key)>128 or key in idx:return error("RuleIndex",i,-1,-1)
        idx[key]=row["value"]
    if marker not in idx:return error("RuleMissing",-1,-1,-1)
    replacement=idx[marker]
    for n,l,k in ((len(label),1024,"TextLimit"),(len(marker),128,"NeedleLimit"),(len(replacement),1024,"ReplacementLimit")):
        if n>l:return error(k,-1,n,l)
    if not marker:return error("EmptyNeedle",-1,0,1)
    if max_matches<0:return error("InvalidMatchLimit",-1,max_matches,0)
    if max_matches>1024:return error("InvalidMatchLimit",-1,max_matches,1024)
    if max_output_scalars<0:return error("InvalidOutputLimit",-1,max_output_scalars,0)
    if max_output_scalars>4096:return error("InvalidOutputLimit",-1,max_output_scalars,4096)
    pos=0; count=0; chunks=[]
    # Search by the independently implemented CPython Unicode substring search,
    # not the Core's slice/scan loop. Keep chunks; compare actual result with
    # Python str.replace instead of the implementation under test.
    while True:
        at=label.find(marker,pos)
        if at<0:break
        count+=1
        if count>max_matches:return error("MatchLimit",at,count,max_matches)
        chunks.append(label[pos:at]);chunks.append(replacement)
        size=sum(map(len,chunks))
        if size>max_output_scalars:return error("OutputLimit",at,size,max_output_scalars)
        pos=at+len(marker)
    chunks.append(label[pos:]); expected=label.replace(marker,replacement)
    assert expected=="".join(chunks) and count==label.count(marker)
    if len(expected)>max_output_scalars:return error("OutputLimit",len(label),len(expected),max_output_scalars)
    return {"case":"Ok","value":{"text":expected,"count":count}}

def args(text,needle,replacement,mm=1024,mo=4096,rows=None):
    return dict(rows=[{"key":needle,"value":replacement}] if rows is None else rows,label=text,marker=needle,max_matches=mm,max_output_scalars=mo)

# Explicit business expectations then generated independent expected records.
cases=[
 ("mixed_order_label",args("订单#待审🙂/待审","待审","已复核")),
 ("emoji_marker",args("📦中📦","📦","箱")),
 ("literal_meta",args("ID.*\1 ID.*\1","ID.*\1","$已确认")),
 ("combining_not_normalized",args("é/e\u0301/é","e\u0301","X")),
 ("zwj_not_grapheme",args("👩‍💻-👩","👩","工程师")),
 ("nonoverlap",args("aaaaa","aa","X")),
 ("no_recursive_replacement",args("aaaa","a","aa")),
 ("deletion",args("标记-标记","标记","")),
 ("no_match_zero_limit",args("原样🙂","未出现","x",0,4)),
 ("empty_text",args("","x","🙂",0,0)),
 ("empty_marker",args("原文","","x")),
 ("match_limit",args("🙂🙂🙂","🙂","X",2,100)),
 ("zero_match_cap",args("A","A","B",0,10)),
 ("tail_output_limit",args("ABCD","A","x",10,3)),
 ("match_output_limit",args("A中A","A","🙂🙂",10,3)),
 ("output_exact_boundary",args("AAAA","A","🙂"*1024,4,4096)),
 ("output_one_below",args("AAAA","A","🙂"*1024,4,4095)),
 ("text_exact_boundary",args("中"*1024,"中","A",1024,1024)),
 ("text_over_boundary",args("中"*1025,"中","A")),
 ("replacement_over_boundary",args("A","A","x"*1025)),
 ("negative_match_limit",args("A","A","B",-1,10)),
 ("excess_match_limit",args("A","A","B",1025,10)),
 ("negative_output_limit",args("A","A","B",1,-1)),
 ("excess_output_limit",args("A","A","B",1,4097)),
 ("duplicate_rule",args("A","A","B",rows=[{"key":"A","value":"B"},{"key":"A","value":"C"}])),
 ("missing_rule",args("A","A","B",rows=[{"key":"X","value":"B"}])),
]
if __name__=="__main__":
    with Path(sys.argv[1]).open("x",encoding="utf-8") as f:
        for n,a in cases:
            expected=oracle(**a)
            f.write("case("+repr(n)+", "+", ".join(k+"="+repr(v) for k,v in a.items())+", expected="+repr(expected)+")\n")
