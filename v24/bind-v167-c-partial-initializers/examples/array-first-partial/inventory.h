struct Inventory {
    long slots[4];
    long base;
    long debt;
};
long stock_adjust(struct Inventory *p, long index, long delta);
long stock_quote(const struct Inventory *p, long index, long price);
long stock_checkout(long index, long delta, long price);
