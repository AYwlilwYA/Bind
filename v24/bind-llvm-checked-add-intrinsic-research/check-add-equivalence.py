#!/usr/bin/env python3
"""Prove full 64-bit signed-add old wide-range check vs value+overflow bit."""
import ctypes as c
z=c.CDLL('/usr/lib/x86_64-linux-gnu/libz3.so.4');P=c.c_void_p
for n,ret,args in [('Z3_mk_config',P,[]),('Z3_mk_context',P,[P]),('Z3_eval_smtlib2_string',c.c_char_p,[P,c.c_char_p]),('Z3_del_config',None,[P]),('Z3_del_context',None,[P])]:
 f=getattr(z,n);f.restype=ret;f.argtypes=args
conf=z.Z3_mk_config();ctx=z.Z3_mk_context(conf);z.Z3_del_config(conf)
s=b"""(set-logic QF_BV)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(define-fun w () (_ BitVec 128) (bvadd ((_ sign_extend 64) a) ((_ sign_extend 64) b)))
(define-fun narrow () (_ BitVec 64) (bvadd a b))
(define-fun oldbad () Bool (or (bvslt w #xffffffffffffffff8000000000000000) (bvsgt w #x00000000000000007fffffffffffffff)))
(define-fun newbad () Bool (and (= ((_ extract 63 63) a) ((_ extract 63 63) b)) (not (= ((_ extract 63 63) a) ((_ extract 63 63) narrow)))))
(assert (or (not (= ((_ extract 63 0) w) narrow)) (not (= oldbad newbad))))
(check-sat)
"""
try:
 r=z.Z3_eval_smtlib2_string(ctx,s);print(r.decode().strip());assert r==b'unsat\n'
finally:z.Z3_del_context(ctx)
