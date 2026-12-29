namespace inventory {
struct Batch { long values[3]; long adjustment; };
struct Returns { long values[3]; long adjustment; };
struct Ledger { Batch sale; Returns returned; bool flags[2]; };
long saleValue(Batch batch, long limit);
long returnValue(Returns batch, long limit);
long ledgerTotal(Ledger ledger, long limit);
long total(long a, long b, long c, long adjustment, long limit, bool flag);
}
