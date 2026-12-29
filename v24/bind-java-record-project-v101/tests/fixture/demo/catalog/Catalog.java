package demo.catalog;
import java.util.List;

public final class Catalog {
    public record Sale(long units, boolean active) {}
    public record Returned(long units, boolean active) {}
    public record Ledger(List<Sale> sales, List<Returned> returns) {}

    public static List<Sale> sales(long mode, long units, long rate, boolean active) {
        if (mode == 0L) {
            return List.of(new Sale(Math.multiplyExact(units, rate), active));
        }
        return List.of(new Sale(Math.multiplyExact(units, rate), active), new Sale(units, true), new Sale(rate, false));
    }

    public static List<Returned> returns(long mode, long units, long rate, boolean active) {
        if (mode == 0L) {
            return List.of(new Returned(units, active));
        }
        return List.of(new Returned(rate, active), new Returned(units, true));
    }

    public static Ledger ledger(long mode, long units, long rate, boolean active) {
        final List<Sale> sold = sales(mode, units, rate, active);
        final List<Returned> back = returns(mode, units, rate, active);
        return new Ledger(sold, back);
    }
}
