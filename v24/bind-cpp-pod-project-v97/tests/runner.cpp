#include "inventory.hpp"
#include <iostream>
int main() {
  long a,b,c,adjustment,limit; bool flag;
  while (std::cin >> a >> b >> c >> adjustment >> limit >> flag)
    std::cout << inventory::total(a,b,c,adjustment,limit,flag) << '\n';
}
