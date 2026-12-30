typedef long (*order_fn)(long, long);
extern long ascending(long a, long b);
extern long descending(long a, long b);
extern order_fn choose_order(long mode);
extern long rank3(order_fn cmp, long a, long b, long c, long rank);
extern long ranked(long mode, long a, long b, long c, long rank);
