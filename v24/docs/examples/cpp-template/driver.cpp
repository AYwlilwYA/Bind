#include "pricing.hpp"
#include <iostream>
int main() {
    long a; bool member;
    while (std::cin >> a >> member) std::cout << parcel::quote(a,member) << '\n';
}
