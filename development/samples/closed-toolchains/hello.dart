import 'dart:io';
void main(List<String> args) {
  if (args.isNotEmpty && args.first == 'fail') {
    stderr.writeln('EXPECTED_FIXTURE_FAILURE');
    exit(1);
  }
  final value = [1, 2, 3, 4].map((x) => x * x).reduce((a, b) => a + b);
  if (value != 30) throw StateError('squares');
  print('CLOSED_TOOLCHAIN_OK:$value');
}
