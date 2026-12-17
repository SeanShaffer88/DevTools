# Feelprint — developer notes

Date: 2026-12-11.
Repo: SeanShaffer88/Feelprint.
State: v0.2.0 pushed to main at `7973f1b`, workflow at `e7f38bf`. v0.2.1 released and verified. See file 21 for the release workflow job.

## What changed in v0.2.0

- `feelprint.py` calls FFmpeg and FFprobe directly through subprocess.
- The old path called a PowerShell script from the sibling VideoToFrames repo.
- The new call returns the same JSON shape: ok, folder, frames.
- Frames land in a `frames` folder inside the clip cache.
- The ffprobe name follows the ffmpeg file name.
- That detail lets non-Windows runs find `ffprobe`.
- `.github/workflows/release.yml` dropped the sibling VideoToFrames checkout.
- The pinned sibling ref was `5e2f1ecbf1fe99a14a270c939dca3cb54d614d2f`.
- `scripts/package_release.py` BUILD-INFO now lists only Python 3.10+ and FFmpeg/FFprobe 6+.
- The README states the truth plainly.
- The ZIP is one self-contained source package.
- Python and FFmpeg must be installed at run time.
- It is not a standalone executable.
- VERSION went 0.1.0 to 0.2.0.
- CHANGELOG.md has the 0.2.0 entry in ASD-STE100.
- A new `release-notes/v0.2.0.md` exists.

## Traps

- Do not rewrite history records.
- The 0.1.0 changelog entry, VERIFICATION.md, and `release-notes/v0.1.0.md` still name VideoToFrames.
- They describe the shipped 0.1.0.
- They stay unchanged on purpose.
- A sibling-repo dependency breaks on a clean machine.
- Remove sibling checkouts when a direct tool call does the same job.
- Name honesty matters.
- A source package is not an executable.
- Say which one you ship.

## Checks

- The full test suite passes.
- It includes the extracted-pixel centre check and the variable-frame-rate test.
- Packaging builds the 0.2.0 ZIP.
- The archive verifier passes.
- Windows runtime stays Unverified: the `.cmd` launchers, the verifier cmd.exe step, and the headless-Chrome browser test.

## Block history

- A connector 429 stopped the first fetch partway.
- A scheduled resume was blocked by an execution-risk check.
- SEAN approved the work by name.
- The build then ran in the same day.
- Lesson: a blocked resume needs a named approval, not a retry loop.
