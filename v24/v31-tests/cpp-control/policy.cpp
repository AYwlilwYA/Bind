namespace policy {
 bool identity(bool x) { return x; }
 bool invert(bool x) { return !x; }
 bool choose(int x) { if(x > 0) return true; return false; }
 bool both(bool a,bool b) { return a && b; }
 bool same(bool a,bool b) { return a==b; }
 bool via(bool x) { return invert(x); }
 bool constants() { return same(true,false); }
 bool gate(bool a,int n) { return a && choose(n); }
 bool safe(bool enabled,int d) { return enabled && 12 / d > 1; }
 bool toggled(bool x) { bool y=x; y=!y; return y; }
 int sum(int n) { int total=0; while(n > 0) { total+=n; --n; } return total; }
 int count(int n) { int total=0; for(int i=0; i<n; i++) { total+=i; } return total; }
 int ordered(int x) { int a=x; a=a+1; int b=a+2; return b+a; }
 int overload(bool x) { if(x) return 1; return 0; }
 int overload(int x) { return x+10; }
 int use(bool x) { return overload(x); }
}
