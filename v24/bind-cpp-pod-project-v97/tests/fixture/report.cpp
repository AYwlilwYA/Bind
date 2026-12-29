#include "inventory.hpp"
namespace inventory {
long ledgerTotal(Ledger ledger, long limit) {
  long s = saleValue(ledger.sale, limit);
  const long r = returnValue(ledger.returned, limit);
  for (const bool flag : ledger.flags) {
    if (flag) { s = s + r; }
  }
  for (const long item : ledger.sale.values) {
    if (item < 0L) { s = s + item; }
  }
  return s;
}
long total(long a, long b, long c, long adjustment, long limit, bool flag) {
  const Batch sales = Batch{{a,b,c},adjustment};
  const Returns returns = Returns{{c,a,b},0L};
  const Ledger ledger = Ledger{sales,returns,{flag,true}};
  return ledgerTotal(ledger,limit);
}
}
