// Independent external application. Imports only the generated library.
import demo.bind.Settlement;
import java.io.BufferedReader;
import java.io.InputStreamReader;
public final class Consumer {
    static long n(String s) { return Long.parseLong(s); }
    static boolean b(String s) { return Boolean.parseBoolean(s); }
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        String line;
        while ((line = in.readLine()) != null) {
            String[] p = line.split(" ");
            try {
                Object result;
                switch (p[0]) {
                    case "report": result = Settlement.report(n(p[1]),n(p[2]),b(p[3]),n(p[4]),n(p[5])); break;
                    case "quote": result = Settlement.quote(n(p[1]),b(p[2]),n(p[3]),n(p[4])); break;
                    case "eligible": result = Settlement.eligible(b(p[1]),n(p[2]),n(p[3])); break;
                    case "triangle": result = Settlement.triangle(n(p[1])); break;
                    case "risk": result = Settlement.risk(n(p[1]),n(p[2])); break;
                    case "checkDivide": result = Settlement.checkDivide(n(p[1]),b(p[2]),n(p[3])); break;
                    default: throw new IllegalArgumentException("Unexpected test method");
                }
                System.out.println("OK " + result);
            } catch (Settlement.BindTrap e) { System.out.println("ERR " + e.code); }
        }
    }
}
