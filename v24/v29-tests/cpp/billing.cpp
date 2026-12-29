namespace billing {
  int fee(int x) { if(x < 10) return x + 3; else return x - 1; }
  long fee(long x) { return x + 20; }
  template<typename T> T fee(T x) { return x - 2; }
  template int fee<int>(int);
  template long fee<long>(long);
  namespace retail { int fee(int x) { return x * 2; } }
  int quote(int x) { if (x < 0) return fee<int>(x); return fee(x); }
  long quote(long x) { return fee(x); }
  int ratio(int x, int y) { return x / y; }
  int remainder(int x) { return x % 7; }
  int guarded(int x) { if (x != 0 && 12 / x > 1) return 1; return 0; }
}
