# Release Bin (local pilot)

Compare two explicitly chosen, already staged folders. Stop builds and other writers first. Use separate local directories. The tool does not run, copy, remove, or publish their files. It does not contact a service.

    py -3 project_desk.py release-bin --baseline .\old-stage --candidate .\new-stage

The JSON report lists each file as added, missing, changed, or unchanged. Each row shows SHA-256 values for both sides. To accept intentional differences, review the paths and hashes independently and save only the reviewed entries in a UTF-8 JSON list:

    [
      {
        "path": "docs/marker.txt",
        "before": null,
        "after": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
      }
    ]

Use forward slashes and exact path spelling. In this synthetic example, the candidate adds an empty docs/marker.txt file. For an intentional removal, set after to null and specify the exact baseline hash; specify both hashes for a change.

    py -3 project_desk.py release-bin --baseline .\old-stage --candidate .\new-stage --expectations .\review.json

- Exit 0: the files match, or every difference exactly matches its reviewed entry.
- Exit 1: unexpected differences or reviewed entries not observed. An item missing on both sides cannot meet an expectation.
- Exit 2: invalid input or scan cannot verify the comparison. This includes missing/empty/nested inputs, symlinks, reparse points, unsafe Windows names, and case, normalized Unicode, or file/directory collisions.

Per directory: at most 10,000 entries, 8 GiB of file bytes, and 32 levels. Remote Windows drives and device paths are unsupported. Use on quiescent staging copies, not writable-by-others folders. Mutation checks catch some incidental changes; they are not an atomic filesystem snapshot or a boundary against an attacker with write access.

The comparison proves only regular-file paths and byte hashes from the scan. It does not inspect archive internals, empty-directory parity, alternate streams, permissions, timestamps, installer behavior, signatures, or correspondence with a source revision. An omitted file that was absent from both folders needs a manifest check. Use Windows Proof for expected evidence from one candidate and Compare-DevBuild for build/input/config comparison. This pilot is not a release gate.

Run synthetic tests from this folder with py -3 -m unittest -v test_release_bin.
