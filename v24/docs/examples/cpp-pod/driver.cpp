#include "pricing.hpp"
#include <iostream>
int main() {
    long a, b;
    while (std::cin >> a >> b) std::cout << parcel::checkout(a,b) << '\n';
}
