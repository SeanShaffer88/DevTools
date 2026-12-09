#!/usr/bin/env python3
"""Static checks for a PortableApps.com package tree.

Usage:
  python3 check-package.py [--launcher-mode pal|custom] path/to/AppNamePortable

The default PAL mode checks the Launcher INI against the machine-readable
schema in paf-data.json. Use --launcher-mode custom only when the package has
its own launcher instead of the PortableApps.com Launcher; custom launcher
behavior is outside this static check and needs the independent tests in
docs/22-appwrap-portable-launcher-lessons.md.

Warnings are advisory. A pass is not proof of runtime portability, a clean
host, installer acceptance, licensing, or release readiness.
"""

import argparse
import configparser
import json
import re
import sys
from pathlib import Path, PureWindowsPath


FAIL = "FAIL"
WARN = "WARN"
OK = "OK  "
DATA = json.loads(Path(__file__).with_name("paf-data.json").read_text(encoding="utf-8"))


def read_ini(path):
    """Read PAF INI literally; percent tokens are PAL syntax, not interpolation."""
    parser = configparser.ConfigParser(
        interpolation=None,
        strict=True,
        delimiters=("=",),
        empty_lines_in_values=False,
    )
    parser.optionxform = str
    with open(path, encoding="utf-8-sig") as stream:
        parser.read_file(stream)
    return parser


def get(parser, section, key):
    if section not in parser:
        return None
    return parser.get(section, key, raw=True, fallback=None)


def safe_relative_path(value):
    """Return Windows path parts when value is package-relative, else None."""
    if not value or "\x00" in value:
        return None
    path = PureWindowsPath(value.strip())
    if path.drive or path.root or path.is_absolute():
        return None
    parts = tuple(part for part in path.parts if part not in ("", "."))
    if not parts or any(part == ".." or ":" in part for part in parts):
        return None
    return parts


def check_relative_target(base, value, label, expect, report):
    parts = safe_relative_path(value)
    if parts is None:
        report(FAIL, f"{label} must be a safe relative path")
        return
    target = base
    for part in parts:
        target = target / part
    try:
        target.resolve().relative_to(base.resolve())
    except ValueError:
        report(FAIL, f"{label} resolves outside its allowed directory")
        return
    exists = target.is_file() if expect == "file" else target.is_dir()
    if exists:
        report(OK, f"{label} target exists")
    else:
        report(WARN, f"{label} target is not in the tree yet: {value}")


def check_safe_relative_value(value, label, report):
    if safe_relative_path(value) is None:
        report(FAIL, f"{label} must be a safe relative path")


def section_base(section, schema):
    for base, pattern in schema.get("numberedSections", {}).items():
        if re.fullmatch(pattern, section):
            return base
    return section


def validate_ini_schema(parser, schema, label, report):
    allowed_sections = set(schema.get("sections", ()))
    section_keys = schema.get("sectionKeys", {})
    arbitrary = set(schema.get("arbitraryKeySections", ()))
    patterns = {
        section: [re.compile(pattern) for pattern in values]
        for section, values in schema.get("keyPatterns", {}).items()
    }

    if parser.defaults():
        report(FAIL, f"{label} uses an undocumented [DEFAULT] section")

    for section in parser.sections():
        base = section_base(section, schema)
        if base not in allowed_sections:
            report(FAIL, f"{label} section [{section}] is not documented")
            continue

        keys = section_keys.get(base, [])
        section_patterns = patterns.get(base, [])
        seen_folded = {}
        for key, _value in parser.items(section, raw=True):
            folded = key.casefold()
            if folded in seen_folded and seen_folded[folded] != key:
                report(
                    FAIL,
                    f"{label} [{section}] repeats key {seen_folded[folded]!r} "
                    f"with different casing as {key!r}",
                )
                continue
            seen_folded[folded] = key
            if base in arbitrary:
                continue
            if key in keys or any(pattern.fullmatch(key) for pattern in section_patterns):
                continue
            report(FAIL, f"{label} [{section}] key {key!r} is not documented")

    return True


def validate_numbered_sections(parser, schema, report):
    for base, pattern in schema.get("numberedSections", {}).items():
        numbers = sorted(
            int(match.group(1))
            for section in parser.sections()
            if (match := re.fullmatch(pattern, section))
        )
        if numbers and numbers != list(range(1, numbers[-1] + 1)):
            report(FAIL, f"Launcher {base} sections must be consecutive from 1")


def validate_numbered_keys(parser, schema, report):
    for section, groups in schema.get("numberedKeyGroups", {}).items():
        if section not in parser:
            continue
        keys = {key for key, _value in parser.items(section, raw=True)}
        for group in groups:
            pattern = re.compile(group["pattern"])
            numbers = sorted({
                int(match.group(1))
                for key in keys
                if (match := pattern.fullmatch(key))
            })
            if not numbers:
                continue
            maximum = group.get("max")
            if numbers != list(range(1, numbers[-1] + 1)):
                report(FAIL, f"installer.ini [{section}] {group['prefix']} entries must be consecutive from 1")
            if maximum is not None and numbers[-1] > maximum:
                report(FAIL, f"installer.ini [{section}] {group['prefix']} supports at most {maximum} entries")
            for number in numbers:
                for suffix in group.get("suffixes", []):
                    expected = f"{group['prefix']}{number}{suffix}"
                    if expected not in keys:
                        report(FAIL, f"installer.ini [{section}] {expected} is missing")


def check_appinfo(package, report):
    path = package / "App" / "AppInfo" / "appinfo.ini"
    if not path.is_file():
        report(FAIL, "App/AppInfo/appinfo.ini missing")
        return None, None
    try:
        info = read_ini(path)
    except (OSError, UnicodeError, configparser.Error) as exc:
        report(FAIL, f"appinfo.ini does not parse: {exc}")
        return None, None

    schema = DATA["appinfo"]
    validate_ini_schema(info, {
        "sections": list(schema["sections"]),
        "sectionKeys": schema["sections"],
        "keyPatterns": schema.get("keyPatterns", {}),
        "arbitraryKeySections": schema.get("arbitraryKeySections", []),
    }, "appinfo.ini", report)

    if get(info, "Format", "Type") != schema["formatType"]:
        report(FAIL, f"[Format] Type must be {schema['formatType']}")
    if get(info, "Format", "Version") != schema["formatVersion"]:
        report(FAIL, f"[Format] Version must be {schema['formatVersion']}")
    else:
        report(OK, f"appinfo.ini [Format] Type/Version correct ({schema['formatVersion']})")

    required = (
        ("Details", "Name"),
        ("Details", "AppID"),
        ("Details", "Publisher"),
        ("Details", "Homepage"),
        ("Details", "Category"),
        ("Details", "Description"),
        ("Details", "Language"),
        ("Version", "PackageVersion"),
        ("Version", "DisplayVersion"),
        ("Control", "Start"),
        ("Control", "Icons"),
    )
    for section, key in required:
        if not (get(info, section, key) or "").strip():
            report(FAIL, f"[{section}] {key} missing or empty")

    appid = (get(info, "Details", "AppID") or "").strip()
    folder = package.name
    if appid:
        if not re.fullmatch(r"[A-Za-z0-9.+_-]+", appid):
            report(FAIL, f"AppID {appid!r} contains characters outside the documented set")
        elif appid == folder or appid.startswith(folder + "-"):
            report(OK, f"AppID is compatible with package folder ({appid})")
            if appid == folder:
                report(WARN, "third-party packages must add the publisher-domain or PortableApps.com username suffix")
        else:
            report(FAIL, f"AppID {appid!r} must match {folder!r} or use its documented publisher suffix")

    category = get(info, "Details", "Category")
    if category and category not in schema["categories"]:
        report(FAIL, f"Category {category!r} is not one of the 10 fixed values")
    language = get(info, "Details", "Language")
    if language and language not in schema["languages"]:
        report(FAIL, f"Language {language!r} is not a documented Format 3.9 language")

    description = get(info, "Details", "Description") or ""
    if len(description) > schema["descriptionMaxChars"]:
        report(FAIL, f"Description is {len(description)} chars (max {schema['descriptionMaxChars']})")

    version_pattern = re.compile(schema["packageVersionPattern"])
    package_version = get(info, "Version", "PackageVersion") or ""
    if not version_pattern.fullmatch(package_version):
        report(FAIL, f"PackageVersion {package_version!r} is not exactly 4 numeric parts")

    for section in info.sections():
        for key, value in info.items(section, raw=True):
            if '"' in value and not (section == "Details" and key == "Trademarks"):
                report(FAIL, f"double quote in appinfo value [{section}] {key}")

    for key in ("Shareable", "OpenSource", "Freeware", "CommercialUse"):
        value = get(info, "License", key)
        if value is not None and value.lower() not in ("true", "false"):
            report(FAIL, f"[License] {key} must be true or false")

    icons = get(info, "Control", "Icons") or ""
    if icons and (not icons.isdigit() or int(icons) < 1):
        report(FAIL, "[Control] Icons must be a positive integer")
    elif icons.isdigit():
        numbered_icons = [
            (key, int(match.group(1)))
            for key, _value in info.items("Control", raw=True)
            if (match := re.fullmatch(r"(?:Start|Name|ExtractIcon)(\d+)", key))
        ] if "Control" in info else []
        for key, number in numbered_icons:
            if number < 1 or number > int(icons):
                report(FAIL, f"[Control] {key} is outside Icons={icons}")
        if int(icons) > 1:
            for number in range(1, int(icons) + 1):
                for key in (f"Start{number}", f"Name{number}"):
                    if not (get(info, "Control", key) or "").strip():
                        report(FAIL, f"[Control] Icons={icons} requires {key}")
        appinfo_dir = path.parent
        pngs = [f for f in appinfo_dir.iterdir() if f.name.startswith("appicon_") and f.suffix.lower() == ".png"]
        if not (appinfo_dir / "appicon.ico").is_file():
            report(WARN, "appicon.ico missing (add before release)")
        if len(pngs) < int(icons):
            report(WARN, f"appicon PNG set incomplete ({len(pngs)} found); see docs/01")

    start = (get(info, "Control", "Start") or "").strip()
    if start:
        report(OK, f"[Control] Start = {start}")
        check_relative_target(package, start, "[Control] Start", "file", report)
    for key, value in info.items("Control", raw=True) if "Control" in info else []:
        if (key.startswith("Start") and key != "Start") or key == "ExitEXE":
            if value.strip():
                check_relative_target(package, value.strip(), f"[Control] {key}", "file", report)

    return info, start


def check_launcher(package, info, launcher_mode, report):
    if launcher_mode == "custom":
        report(WARN, "custom launcher mode: PAL INI and launcher runtime behavior are not validated")
        return

    appid = (get(info, "Details", "AppID") or "").strip()
    start = (get(info, "Control", "Start") or "").strip()
    expected_start = f"{appid}.exe" if appid else ""
    if start != expected_start:
        report(FAIL, f"PAL mode requires [Control] Start={expected_start!r}; use custom mode for a different launcher")

    launcher_dir = package / "App" / "AppInfo" / "Launcher"
    if not launcher_dir.is_dir():
        report(FAIL, "App/AppInfo/Launcher directory missing in PAL mode")
        return
    launcher_path = launcher_dir / f"{appid}.ini"
    if not launcher_path.is_file():
        found = sorted(p.name for p in launcher_dir.glob("*.ini"))
        report(FAIL, f"App/AppInfo/Launcher/{appid}.ini missing (found: {found or 'none'})")
        return
    report(OK, f"launcher INI named for AppID ({appid}.ini)")

    try:
        launcher = read_ini(launcher_path)
    except (OSError, UnicodeError, configparser.Error) as exc:
        report(FAIL, f"launcher INI does not parse: {exc}")
        return

    schema = DATA["launcherIni"]
    validate_ini_schema(launcher, schema, "launcher INI", report)
    validate_numbered_sections(launcher, schema, report)
    if get(launcher, "Launch", "AppName") is not None:
        report(WARN, "[Launch] AppName is deprecated; let PAL derive it from appinfo.ini")
    if any(re.fullmatch(r"Service\d+", section) for section in launcher.sections()):
        report(WARN, "[ServiceN] is documented but disabled in PAL 2.2; do not rely on it")

    if "Launch" not in launcher:
        report(FAIL, "launcher INI has no [Launch] section")
        return
    program_keys = (
        "ProgramExecutable",
        "ProgramExecutable64",
        "ProgramExecutableWhenParameters",
        "ProgramExecutableWhenParameters64",
    )
    if not (get(launcher, "Launch", "ProgramExecutable") or "").strip():
        report(FAIL, "[Launch] ProgramExecutable missing")
    for key in program_keys:
        value = (get(launcher, "Launch", key) or "").strip()
        if value:
            check_relative_target(package / "App", value, f"[Launch] {key}", "file", report)

    working_directory = (get(launcher, "Launch", "WorkingDirectory") or "").strip()
    if working_directory:
        check_relative_target(package / "App", working_directory, "[Launch] WorkingDirectory", "directory", report)

    registry_sections = {
        "RegistryKeys",
        "RegistryValueWrite",
        "RegistryCleanupIfEmpty",
        "RegistryCleanupForce",
        "RegistryValueBackupDelete",
        "QtKeysCleanup",
    }
    if any(section in launcher for section in registry_sections):
        if (get(launcher, "Activate", "Registry") or "").lower() != "true":
            report(FAIL, "registry sections require [Activate] Registry=true")

    xml_sections = ("FileWrite", "LanguageFile")
    needs_xml = False
    for section in launcher.sections():
        if any(section.startswith(base) for base in xml_sections):
            if (get(launcher, section, "Type") or "").lower() in ("xml attribute", "xml text"):
                needs_xml = True
    if needs_xml and (get(launcher, "Activate", "XML") or "").lower() != "true":
        report(FAIL, "XML FileWriteN/LanguageFile types require [Activate] XML=true")


def check_installer(package, report):
    path = package / "App" / "AppInfo" / "installer.ini"
    if not path.exists():
        return
    try:
        installer = read_ini(path)
    except (OSError, UnicodeError, configparser.Error) as exc:
        report(FAIL, f"installer.ini does not parse: {exc}")
        return

    schema = DATA["installerIni"]
    validate_ini_schema(installer, {
        "sections": DATA["installerIniSections"],
        "sectionKeys": schema.get("sectionKeys", {}),
        "keyPatterns": schema.get("keyPatterns", {}),
        "arbitraryKeySections": schema.get("arbitraryKeySections", []),
    }, "installer.ini", report)
    validate_numbered_keys(installer, schema, report)
    for section in installer.sections():
        for key, value in installer.items(section, raw=True):
            if '"' in value:
                report(FAIL, f"double quote in installer.ini value [{section}] {key}")
            if not value.strip():
                continue
            is_package_path = (
                (section == "DownloadFiles" and (
                    key in {"DownloadTo", "DownloadInnoExtractTo", "DownloadInnoExtractFrom"}
                    or re.fullmatch(r"(?:Download2)?(?:AdvancedExtract|DoubleExtract)\d+To", key)
                ))
                or (section == "OptionalComponents" and re.fullmatch(r"Optional(?:Directory|File)\d+", key))
                or (section in {
                    "DirectoriesToPreserve",
                    "FilesToPreserve",
                    "DirectoriesToRemove",
                    "FilesToRemove",
                })
                or (section == "CopyLocalFiles" and key == "CopyToDirectory")
                or (section == "LegacyVersions" and key == "Legacy32RemoveAppSubDirectory")
            )
            if is_package_path:
                check_safe_relative_value(
                    value.strip(),
                    f"installer.ini [{section}] {key}",
                    report,
                )

    if "Languages" in installer:
        languages = dict(installer.items("Languages", raw=True))
        if (languages.get("ENGLISH") or "").lower() != "true":
            report(FAIL, "installer.ini [Languages] requires ENGLISH=true")
        for key, value in languages.items():
            if value.lower() not in ("true", "false"):
                report(FAIL, f"installer.ini [Languages] {key} must be true or false")
    if "MainDirectories" in installer:
        value = (get(installer, "MainDirectories", "RemoveDataDirectory") or "").lower()
        if value == "true":
            report(FAIL, "[MainDirectories] RemoveDataDirectory=true deletes user data on upgrade")

    if "DownloadFiles" in installer:
        keys = dict(installer.items("DownloadFiles", raw=True))
        for prefix in ("Download", "Download2"):
            if keys.get(prefix + "URL"):
                digest = (keys.get(prefix + "SHA256") or "").strip()
                if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
                    report(FAIL, f"[DownloadFiles] {prefix}URL requires a 64-character {prefix}SHA256")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Statically validate a PortableApps.com package tree.")
    parser.add_argument(
        "--launcher-mode",
        choices=("pal", "custom"),
        default="pal",
        help="pal validates the PAL INI; custom checks only package metadata/layout",
    )
    parser.add_argument("package", help="path to the package root")
    args = parser.parse_args(argv)
    package = Path(args.package).expanduser()
    failures = 0

    def report(level, message):
        nonlocal failures
        if level == FAIL:
            failures += 1
        print(f"{level} {message}")

    if not package.is_dir():
        report(FAIL, f"not a directory: {package}")
        return 1

    if not (package / "App").is_dir():
        report(FAIL, "App directory missing")
    if not (package / "Data").is_dir():
        report(FAIL, "Data directory missing")
    if not (package / "help.html").is_file():
        report(WARN, "help.html missing from the package root")
    if not (package / "Other" / "Source" / "Readme.txt").is_file():
        report(WARN, "Other/Source/Readme.txt missing")

    info, _start = check_appinfo(package, report)
    if info is not None:
        check_launcher(package, info, args.launcher_mode, report)
    check_installer(package, report)

    data_dir = package / "Data"
    if data_dir.is_dir():
        executable_suffixes = {".exe", ".dll", ".sys", ".ocx", ".com", ".cpl", ".scr"}
        binaries = [p.relative_to(package).as_posix() for p in data_dir.rglob("*")
                    if p.is_file() and p.suffix.lower() in executable_suffixes]
        if binaries:
            report(WARN, "possible binary files in Data/: " + ", ".join(binaries[:8]))

    print()
    print("RESULT:", "FAIL — fix the FAIL lines above" if failures else "PASS (warnings are advisory)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
