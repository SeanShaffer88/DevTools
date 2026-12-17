"""Run the reviewed CtxDrop test recipe through the bundled GateRunner."""

import importlib.util
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import project_resume

GATERUNNER = Path(__file__).resolve().parents[1] / "gaterunner" / "gaterunner.py"
TEST_PROJECT = "tests/CtxDrop.Tests/CtxDrop.Tests.csproj"
MANUAL = "Not run: Windows 11 install, upgrade, Restore, and uninstall."


def _verify_checkout(root, expected):
    snapshot = project_resume.snapshot(str(root), commits=0)
    if snapshot["head"] != expected:
        raise ValueError("The checked-out commit does not match --expected-sha.")
    if not snapshot["changes"]["clean"]:
        raise ValueError("The checkout has changes. Use a clean CtxDrop worktree.")
    if not (root / TEST_PROJECT).is_file():
        raise ValueError("The CtxDrop test project is missing from this checkout.")


def _load_gaterunner():
    if not GATERUNNER.is_file():
        raise ValueError("GateRunner is missing. Use a complete DevTools checkout.")
    name = "_project_desk_gaterunner"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, GATERUNNER)
        module = importlib.util.module_from_spec(spec)
        # dataclasses resolves types using the module registry during import.
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            del sys.modules[name]
            raise
    return sys.modules[name]


def _gate(gaterunner, root):
    return gaterunner.Gate(
        "CtxDrop Windows automated checks",
        [
            gaterunner.Step("Check .NET SDK", ["dotnet", "--version"], timeout_sec=60),
            gaterunner.Step(
                "Run the full CtxDrop test suite",
                ["dotnet", "test", TEST_PROJECT, "--configuration", "Release",
                 "--verbosity", "minimal"],
                timeout_sec=900,
                env={"CTXDROP_TEST_CULTURE": ""},
            ),
        ],
        # GateRunner uses this path's parent as the working directory.
        path=root / "global.json",
    )


def run(args):
    try:
        expected = args.expected_sha.lower()
        if not re.fullmatch(r"[0-9a-f]{40}", expected):
            raise ValueError("Use the full 40-character commit for --expected-sha.")
        if args.dry_run and args.log is not None:
            raise ValueError("--dry-run does not write a log. Leave out --log.")
        if not args.dry_run and args.log is None:
            raise ValueError("Give a new log path with --log, or use --dry-run.")

        root = args.repo.resolve()
        _verify_checkout(root, expected)
        runner = _load_gaterunner()
        gate = _gate(runner, root)
        result = io.StringIO()
        report = {
            "recipe": "ctxdrop-check",
            "commit": expected,
            "manual": MANUAL,
        }
        if args.dry_run:
            runner.run_gate(gate, dry_run=True, out=io.StringIO(), json_out=result)
            report["status"] = "plan"
        else:
            if sys.platform != "win32":
                raise ValueError("Run this test recipe on Windows. Use --dry-run to inspect it elsewhere.")
            log = args.log.absolute()
            if log.resolve().is_relative_to(root):
                raise ValueError("Put the log outside the CtxDrop checkout.")
            with log.open("x", encoding="utf-8", errors="replace") as trace:
                report["log"] = str(log)
                try:
                    code = runner.run_gate(gate, out=trace, json_out=result)
                except OSError as exc:
                    trace.write(f"Could not start the test command: {exc}\n")
                    print(f"error: could not start the test command; see {log}", file=sys.stderr)
                    return 2
            try:
                _verify_checkout(root, expected)
            except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                report.update(status="invalidated", error=str(exc))
                print(json.dumps(report))
                return 2
            report["status"] = "passed" if code == 0 else "failed"
        report.update(json.loads(result.getvalue()))
        print(json.dumps(report))
        return 0 if report["status"] in {"passed", "plan"} else 1
    except FileExistsError:
        print("error: the log exists. Choose a new path.", file=sys.stderr)
        return 2
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def register(commands):
    parser = commands.add_parser("ctxdrop-check", help="run the reviewed CtxDrop automated checks")
    parser.add_argument("--repo", type=Path, required=True, help="root of the clean CtxDrop checkout")
    parser.add_argument("--expected-sha", required=True, help="full commit SHA to check")
    parser.add_argument("--dry-run", action="store_true", help="check Git and show the plan without running it")
    parser.add_argument("--log", type=Path, help="new log path outside the checkout for an actual run")
    parser.set_defaults(handler=run)
