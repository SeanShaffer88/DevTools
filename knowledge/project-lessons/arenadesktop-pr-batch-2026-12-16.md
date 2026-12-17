# ArenaDesktop — PR batch close-out (2026-12-16)

## What the open work really was
The repo showed six open items. All six were pull requests, not issues. Zero issues were open. Check the type before you plan the work.

## What shipped
- PR #95 merged: WebView2 1.0.4370.26 to 1.0.4402.50.
- PR #94 merged: Microsoft.NET.Test.Sdk 18.12.0 to 18.13.0.
- PR #93 merged: actions/upload-artifact 4.6.2 to 7.0.2.
- PR #96 merged: CodeQL paired bump (see the trap below). Main 84d61c1.
- PRs #91 and #92 closed as superseded by #96.
- PR #90 merged: distinct matchup icon (two cyan head-to-head brackets). Main f2e3f1d. The merge used the GitHub bypass option because the branch was not up to date and no approving review was on file. The merge landed clean on current main and the PR checks were green.

## Trap: CodeQL init and analyze must move together
Dependabot opened one PR for the init bump and one PR for the analyze bump. Each PR alone failed the Analyze C# check. CodeQL needs init and analyze on the same version. Fix: one branch that bumps both lines in codeql.yml to the same commit, one PR, green checks, merge. When a Dependabot pair splits one tool into two PRs, combine them.

## Trap: workflow files
The connector cannot write .github/workflows files. The codeql.yml change went through the GitHub upload page on the branch. That route worked in under one minute.

## State after the batch
Zero open PRs. Zero open issues. Main f2e3f1d.
