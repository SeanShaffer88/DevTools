# Snipit — window recording draft chain (2026-12-16)

## What the open work really was
Snipit had zero open issues. The four open items were draft pull requests from one work chain: window GIF recording. Check the item type before you plan the work.

## The chain
- #133 proved the capture input. It split WgcCapture.cs so a window gets its own capture item.
- #134 prototyped admission and a bounded GIF sink outside the solution.
- #139 proved one recorder owner. It added RecorderAdmission.cs, unwired.
- #141 is the integration. It wires admission into AppHost and adds the opt-in Window GIF path through the Recorder.

## How supersession was proved
- WgcCapture.cs is byte-identical on the #133 branch and the #141 branch. Same file hash.
- RecorderAdmission.cs on #141 is larger than the #139 version. Every public and internal name from the #139 version exists in the #141 version.
- WindowGifBudget.cs on #141 holds the #134 bounds: 8 fps, 10 seconds, 16 MiB.
- Result: #133, #134, and #139 closed as superseded by #141. Each close comment states the evidence. All branches stay in place.

## Why #141 did not merge
- The branch conflicts with current main in .github/workflows/ci.yml, CHANGELOG.md, and tests/Snipit.WindowsEditorTest/Program.cs.
- The connector cannot write workflow files. The ci.yml conflict needs the GitHub upload route.
- The ROADMAP lists window recording as planned. Its gate is a native Windows 11 check: move the target window and cover it during recording.
- The #141 body also holds the feature out of releases pending qualification.
- Native Windows runtime is Unverified. No field test was asked for.

## Trap
A stack of draft proof PRs can look like four tasks. Read the bodies first. Proofs often say do not merge. The last PR in the chain can hold all earlier work. Prove containment with file hashes and name checks before you close the early PRs.
