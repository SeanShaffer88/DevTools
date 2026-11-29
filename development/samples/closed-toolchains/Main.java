public final class Main {
    public static void main(String[] args) {
        if (args.length != 0 && args[0].equals("fail")) {
            System.err.println("EXPECTED_FIXTURE_FAILURE");
            System.exit(1);
        }
        int value = java.util.stream.IntStream.rangeClosed(1, 4).map(x -> x*x).sum();
        if (value != 30) throw new AssertionError("squares");
        System.out.println("CLOSED_TOOLCHAIN_OK:30");
    }
}
