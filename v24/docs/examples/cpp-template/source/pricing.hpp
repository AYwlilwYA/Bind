namespace parcel {
struct Price { long cents; };
template <class T>
T choose(bool condition, T yes, T no) {
    if (condition) return yes;
    return no;
}
long quote(long cents, bool member);
bool eligible(bool member);
}
