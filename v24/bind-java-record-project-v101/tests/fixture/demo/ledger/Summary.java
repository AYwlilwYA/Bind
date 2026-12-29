package demo.ledger;
import java.util.List;
import demo.catalog.Catalog;

public final class Summary {
    public static long subtotal(Catalog.Ledger ledger, long limit) {
        long total = 0L;
        boolean counted = false;
        for (final Catalog.Sale item : ledger.sales()) {
            if (item.active()) {
                if (item.units() < limit) {
                    total = Math.addExact(total, item.units());
                    counted = true;
                } else {
                    total = Math.addExact(total, 1L);
                }
            } else {
                total = Math.addExact(total, 1L);
            }
        }
        if (counted) {
            for (Catalog.Returned itemBack : ledger.returns()) {
                if (itemBack.active()) {
                    total = Math.subtractExact(total, itemBack.units());
                }
            }
        }
        return total;
    }

    public static long settlement(List<Catalog.Sale> sales, List<Catalog.Returned> returned) {
        long total = 0L;
        for (final Catalog.Sale sale : sales) {
            for (final Catalog.Returned item : returned) {
                if (sale.active()) {
                    total = Math.addExact(total, Math.multiplyExact(sale.units(), item.units()));
                }
            }
        }
        return total;
    }

    public static long firstBelow(List<Catalog.Sale> sales, long limit) {
        for (final Catalog.Sale item : sales) {
            if (item.units() < limit) {
                return item.units();
            }
        }
        return 0L;
    }
}
