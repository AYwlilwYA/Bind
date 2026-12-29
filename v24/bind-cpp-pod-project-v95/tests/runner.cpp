#include "order.hpp"
#include <cstdio>
#include <cstdlib>
#include <cerrno>
int main(int argc,char **argv) {
  if(argc != 8) return 2;
  long values[7];
  for (int i=0;i<7;++i) {
    char *tail=nullptr; errno=0;
    values[i]=std::strtol(argv[i+1],&tail,10);
    if(errno || !tail || *tail) return 3;
  }
  if(values[6]!=0 && values[6]!=1)return 4;
  long out=inventory::total(values[0],values[1],values[2],values[3],values[4],values[5],values[6]!=0);
  std::printf("%ld\n",out);
}
