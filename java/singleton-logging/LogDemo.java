public class LogDemo {
    public static void main(String[] args) {
        LogFormatter a = LogFormatter.getInstance();
        LogFormatter b = LogFormatter.getInstance();
        System.out.println("same instance: " + (a == b));

        a.setRequestId("A");
        System.out.println(a.format("start"));

        b.setRequestId("B");
        System.out.println(b.format("start"));

        System.out.println(a.format("end"));
    }
}

final class LogFormatter {
    private static final LogFormatter INSTANCE = new LogFormatter();

    private LogFormatter() {}

    public static LogFormatter getInstance() {
        return INSTANCE;
    }

    private String requestId;

    public void setRequestId(String id) {
        requestId = id;
    }

    public String format(String event) {
        return "[" + requestId + "] " + event;
    }
}
