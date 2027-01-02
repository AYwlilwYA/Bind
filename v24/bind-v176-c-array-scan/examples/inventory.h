struct Bin {long rows[8];long debt;long matched;};
long scan(struct Bin *s,long stop,long delta);
long quote(const struct Bin *s,long subtotal);
long checkout(long stop,long delta);
