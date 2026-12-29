namespace parcel {
struct Price { long cents; };
struct Quantity { long units; };
long checkout(long cents, long units);
long subtotal(Price price, Quantity quantity);
}
