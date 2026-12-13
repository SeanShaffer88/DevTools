# Validate Windows diagnostics with real fixtures

## Scope and evidence

Source: [HeapTrail PR #2](https://github.com/SeanShaffer88/HeapTrail/pull/2). The [branch run](https://github.com/SeanShaffer88/HeapTrail/actions/runs/49177519616) and [merged Windows x64 run](https://github.com/SeanShaffer88/HeapTrail/actions/runs/49177840671) passed. The tests used synthetic fixture programs to generate real heap captures. These results do not qualify other apps, machines, or dump sources.

## Use the same fixture through both entry points

- Give the desktop importer and CLI the same baseline, changed, and fixed files. Compare the recorded results, not screenshots or a successful exit alone. Include an unchanged control. Use an independent tool to confirm small fixtures where you can assert an exact count.
- A filter selects candidates; it does not prove identity. Assert the full type or record name in structured output. Human reports can add digit separators and size-bucket labels. Do not treat a screen label as a machine identifier.
- Test malformed input on each entry point. Assert the agreed exit code, the useful error on stderr, and no misleading success payload on stdout. Check that the desktop keeps existing state and removes temporary files on cancel.

## Test the cancel contract and the live signal separately

1. Gate on a deterministic cancellation fixture. Assert the exit code and both output streams. HeapTrail's CLI contract is exit `130`, a cancellation message on stderr, and no JSON on stdout.
2. Test real delivery in a separate, bounded run on Windows. Drain **both** stdout and stderr before waiting for the child. A child can finish its work and still hang while writing to a full pipe. Logs or a canceled token in the parent alone do not prove that the child stopped.
3. Classify the live result: **PASS** if the child confirms cancellation, **SKIP** if the runner cannot deliver the signal and the child finishes normally, or **FAIL** with diagnostics if it hangs or returns the wrong result. HeapTrail used a separate process group and a Ctrl+Break fallback after Ctrl+C. Validate the exact runner behavior instead of assuming that sending the signal is proof of delivery.
4. Map a confirmed cancellation outcome to cancellation, not a bad-input error. Keep the malformed-input check separate so it still catches reader failures.

## Measure before raising a limit

- Separate real input collection and import from synthetic graph stress. Record input scale, elapsed time, peak private commit, and output size. Private commit is not resident RAM. Use a high-water counter for short-lived worker processes. Report an unavailable sample as unknown.
- Keep the measured .NET object alive through a forced-GC measurement. Call `GC.KeepAlive` after the measurement if the object has no later use.
- For collectors that can drop data, use tolerances justified by the fixture and the collector. Check the warning when the sampled flag is set. Do not call a conditional warning check proof that a real sampled input was tested. Repeat on larger real inputs before changing a cap.
- Keep legacy runtime fixtures outside the main locked solution when they need their own restore policy. If backward compatibility is a release claim, make the runtime mandatory in CI; do not let missing prerequisites silently skip the gate.

## Make the first CI failure useful

Lead with the failed assertion and its location. Keep stdout and stderr excerpts short and sanitize them before adding them to annotations. Log measurements in a small set of notices. Keep the complete diagnostic record in the normal CI log rather than placing a whole JSON document in an annotation. Stage intended files by path so generated caches do not enter the commit.

**Still unverified in the source example:** a real sampled capture, multi-gigabyte inputs, clean-VM behavior, Windows ARM64/x86, and .NET 7 or earlier. See the [project validation record](https://github.com/SeanShaffer88/HeapTrail/blob/ca24b54741aa9af1b26982f2728cca3848dd69fa/docs/validation.md) for the exact scope.
