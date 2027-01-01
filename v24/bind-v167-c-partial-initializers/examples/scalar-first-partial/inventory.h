struct Inventory {
    long base;
    long slots[4];
    long debt;
};
long stock_adjust(struct Inventory *p, long index, long delta);
long stock_quote(const struct Inventory *p, long index, long price);
long stock_checkout(long index, long delta, long price);
