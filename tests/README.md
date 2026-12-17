# Repository test map

Root-level GitHub Actions workflows are the active CI for this merged repository. Nested component workflows remain reference files; GitHub does not execute workflows from subfolders.

## Active checks

- `checks.yml` parses PowerShell scripts, runs AI utility, Kotlin project-checker, PortableApps package-tool, and WinDevKit tests, audits/tests the development library and acquisition tools, checks resource coverage, and validates knowledge-library links/manifests.
- `repository-validation.yml` runs AI, repository-manifest/link, workflow-tool, Prompt Architect, dependency-free AV-Scrub-Index generated-file, ForAI, AI-resource, and WinDevKit checks on Windows and Ubuntu with Python 3.11 and 3.15, plus Windows PowerShell suites and minimum-version checks. A dedicated Ubuntu job installs AV's optional development requirements and runs the vendor schema validator and unit tests.
- `resource-consumers.yml` exercises source bundles, localization, original assets, Node consumers, a native C++ consumer, and a restricted Docker fixture.
- WinDevKit kits CI runs format, clippy, tests, release builds, and existing per-kit interop/E2E checks for all 36 Rust kits when kit or shared-crate files change. Existing EmbedKit/OCRKit CI fetches are pinned and SHA-256 verified.

## Local checks

From the repository root:

    python -m compileall -q ai_tools workflow_tools
    python -m unittest discover -v
    python development/tools/library.py audit --format text
    python -m unittest discover -s development/tests -v
    python -m unittest discover -s development/acquisitions/tests -v
    python development/tools/resource_coverage.py
    python tests/check_knowledge.py
    python av-scrub-index/scripts/check-generated.py
    python -m pip install -r av-scrub-index/requirements-dev.txt  # optional schema/unit suite
    python av-scrub-index/scripts/validate-schema.py
    python -m pytest -q av-scrub-index/tests

    cd prompt-architect
    python -m unittest discover -s tests -t . -v
    python -m prompt_architect lint .

    cd ../forai
    python scripts/validate.py
    python -m unittest discover -s tests -v

    cd ../ai-resources
    python scripts/validate.py

    cd ../windevkit
    python -m py_compile tools/verify.py tools/publish.py tools/scaffold-dll.py tests/test_verify.py
    python -m unittest discover -s tests -v

AV-Scrub-Index generated-file checks are dependency-free. Its full schema/unit suite uses the optional packages in `av-scrub-index/requirements-dev.txt`; `scripts/check-links.py` performs live network probes and is intentionally opt-in.

On Windows 11 x64, run PowerShell suites from the repository root with PowerShell 7. CI installs .NET 10 for compiler-backed fixtures and initializes the x64 Visual C++ environment for the symbol-vault fixture. Most suites accept temporary work/evidence paths; the strict scenario test creates a unique temporary fixture and removes its own file and directory after checking valid input and duplicate-key rejection.

Checks use synthetic fixtures and mock tools where possible. The AI utility suite covers all 36 commands with synthetic inputs; Blender invocations and optional audio measurements are mocked, and it does not launch Godot, Blender, or ffmpeg. These checks do not certify real-engine imports, real Blender exporter behavior, production loudness compliance, real-device behavior, production deployments, service access, accessibility, or external-resource suitability. Release publishing and the monthly issue-writing link check remain inactive because they publish artifacts or create/update repository issues; enable them only after separate review.

`tests/test_portableapps_package_tools.py` covers PAL INI parsing with
`%PAL%` tokens, schema/key rejection, installer sections and hashes,
path-containment checks, and both scaffolders. The PowerShell 7 scaffold
test skips where `pwsh` is unavailable.

`tests/test_kotlin_check_project.py` covers the Android project
checker's help output and missing-project error behavior.

Test-WindowsDiagnostics skips the intentional native crash by default. Use
-IncludeIntentionalCrash only on a disposable or hosted test bench. Windows
can display a system error even when the failing child is isolated.
