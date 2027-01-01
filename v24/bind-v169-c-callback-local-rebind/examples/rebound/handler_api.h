typedef long (*handler_fn)(long);
extern long base_price(long amount);
extern long discount_price(long amount);
extern handler_fn register_handler(long mode, handler_fn next);
extern handler_fn after_handler(long mode, handler_fn current);
extern long apply_handler(handler_fn current, long amount);
extern long checkout(long mode, long amount);
