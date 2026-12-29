import java.io.BufferedReader;
import java.io.InputStreamReader;
import demo.report.Report;
public final class Runner {
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        String line;
        while ((line = in.readLine()) != null) {
            String[] a = line.split(" ");
            try {
                long value = Report.report(Long.parseLong(a[0]), Long.parseLong(a[1]), Long.parseLong(a[2]), Long.parseLong(a[3]), Long.parseLong(a[4]), Boolean.parseBoolean(a[5]));
                System.out.println("V "+value);
            } catch (ArithmeticException e) {
                System.out.println("E E_OVERFLOW");
            }
        }
    }
}
