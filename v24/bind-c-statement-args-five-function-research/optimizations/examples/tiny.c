long int identity(long int x) { return x; }
long int select_value(_Bool condition, long int yes, long int no) {
    if (condition) return yes;
    return no;
}
long int unsupported_add(long int x) { return x + 1; }
