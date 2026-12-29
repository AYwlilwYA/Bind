package demo.report;
import demo.catalog.Catalog;
import demo.ledger.Summary;

public final class Report {
    public static long report(long kind, long mode, long units, long rate, long limit, boolean active) {
        final Catalog.Ledger ledger = Catalog.ledger(mode, units, rate, active);
        if (kind == 0L) {
            return Summary.subtotal(ledger, limit);
        }
        if (kind == 1L) {
            return Summary.settlement(ledger.sales(), ledger.returns());
        }
        return Summary.firstBelow(ledger.sales(), limit);
    }
}
