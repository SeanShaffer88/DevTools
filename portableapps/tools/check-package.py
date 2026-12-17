#!/usr/bin/env python3
"""check-package.py — the shared PortableApps.com preflight.

One validator for every project. Projects fetch this file from a
pinned DevTools commit at build time (or vendor a copy with a hash);
no project edits its copy. A fix here reaches every project at its
next build.

Usage:
  python3 check-package.py [--release] [--no-launcher] [--launcher-mode pal|custom] path/to/AppNamePortable
  python3 check-package.py [--release] --check-output <file-or-dir> \\
      path/to/AppNamePortable
  python3 check-package.py --check-built path/to/App.paf.exe \\
      [--banner path/to/banner.bmp]
  python3 check-package.py --check-extracted path/to/extracted-dir \\
      [--banner path/to/banner.bmp]

Modes:
  Tree check (default) — static checks on a package tree. Rules from
    AGENTS.md, docs/01, docs/02, docs/04 of this repo; the same
    inventories live in paf-data.json next to this script.
  --release — release mode. The gaps that hang or break a build FAIL
    here (non-zero exit): missing help.html, missing appicon.ico,
    missing appicon_16.png / appicon_32.png frames, an installer or
    launcher pin that differs from tools-manifest.json, and a
    language-suffixed output name. In normal mode the same items are
    warnings.
  --installer-version / --installer-sha256 / --launcher-version —
    the pins the project builds with, checked against
    tools-manifest.json (override with --manifest).
  --check-output — check a built .paf.exe name (a file, or a folder
    that holds one) against the documented name
    <AppID>_<DisplayVersion>.paf.exe. The builder appends a language
    suffix (for example _English) to single-language builds; that
    form is detected, and --rename-output renames it to the
    documented name. Any other name fails.
  --check-built / --check-extracted — the read-back check on a built
    .paf.exe (or on a folder it was extracted to). This is the only
    approved way to call a portable verified: the file extracts,
    the compiled $PLUGINSDIR\\modern-wizard.bmp hashes equal to the
    source banner (--banner), the PE icon frames match the payload's
    appicon.ico, and installer.ini keeps Data
    (RemoveDataDirectory is not true). Extraction uses 7-Zip
    (--sevenzip, else 7z/7za/7zz on PATH).

Tree checks:
  appinfo.ini
    - App\\AppInfo\\appinfo.ini exists and parses as INI.
    - [Format] Type=PortableApps.comFormat, Version=3.9.
    - [Details] Name, AppID, Publisher, Homepage, Category,
      Description, Language present; AppID equals the folder name;
      Category is one of the 10 fixed values; Description <= 512
      chars; no double quotes in any value.
    - [Version] PackageVersion is exactly 4 numeric parts;
      DisplayVersion present.
    - [Control] Start names <AppID>.exe; Icons count matches the
      appicon PNG set (warning only — icons are binary and are often
      added after the config). With --no-launcher, Start names the
      payload exe directly (App\\<App>\\<exe>), and that file must
      exist in the tree.
  Launcher INI
    - App\\AppInfo\\Launcher\\<AppID>.ini exists (a file named
      launcher.ini, or an INI whose name does not match the AppID,
      is a failure). Skipped entirely with --no-launcher: a
      launcher-less package has no Launcher directory.
    - Every section name is a documented PAL section (unknown INI
      sections/keys fail SILENTLY in the Launcher — that is why this
      check exists). Numbered families FileWriteN / ServiceN allowed.
    - [Launch] ProgramExecutable present, and its target exists under
      App\\ (warning only — binaries may not be copied in yet).
    - [Launch] and [Activate] keys are from the documented key lists.
  installer.ini (optional)
    - If present, every section is a documented installer section,
      and [MainDirectories] RemoveDataDirectory is not true.
  Layout
    - help.html in the package root, Data\\ directory present,
      Other\\Source\\Readme.txt present (warning).

Exit code: 0 = no failures, 1 = at least one FAIL, 2 = bad usage.
Warnings do not fail the run. Python 3, standard library only.
"""

import argparse
import configparser
import hashlib
import json
import ntpath
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

FAIL = "FAIL"
WARN = "WARN"
OK = "OK  "

FORMAT_VERSION = "3.9"
CATEGORIES = [
    "Accessibility", "Development", "Education", "Games",
    "Graphics & Pictures", "Internet", "Music & Video", "Office",
    "Security", "Utilities",
]
LAUNCHER_SECTIONS = {
    "Activate", "DirectoriesCleanupForce", "DirectoriesCleanupIfEmpty",
    "DirectoriesMove", "Environment", "FilesMove", "Language",
    "LanguageFile", "LanguageStrings", "Launch", "LiveMode",
    "QtKeysCleanup", "RegistryCleanupForce", "RegistryCleanupIfEmpty",
    "RegistryKeys", "RegistryValueBackupDelete", "RegistryValueWrite",
}
LAUNCHER_NUMBERED = ("FileWrite", "Service")  # FileWrite1, Service2, ...
LAUNCH_KEYS = {
    "AdditionalParameters", "CleanTemp", "CloseEXE",
    "CommandLineArguments", "DirectoryMoveOK", "DisableSplashScreen",
    "HideCommandLineWindow", "LaunchAppAfterSplash", "MaxOS", "MinOS",
    "NoSpacesInPath", "ProgramExecutable",
    "ProgramExecutable64", "ProgramExecutableWhenParameters",
    "ProgramExecutableWhenParameters64", "RefreshShellIcons",
    "RunAsAdmin", "RunAsAdmin2000", "RunAsAdminXP", "RunAsAdmin2003",
    "RunAsAdminVista", "RunAsAdmin2008", "RunAsAdmin7",
    "RunAsAdmin2008R2", "RunLocally",
    "SingleAppInstance", "SinglePortableAppInstance", "SplashTime",
    "SupportsUNC", "WaitForOtherInstances", "WaitForProgram",
    "WorkingDirectory",
}
ACTIVATE_KEYS = {"INI", "Java", "Registry", "XML"}
FILE_WRITE_KEYS = {
    "Type", "File", "Entry", "Section", "Key", "Value", "Find", "Replace",
    "Attribute", "XPath", "CaseSensitive", "Encoding",
}
LANGUAGE_KEYS = {"Base", "Default", "CheckIfExists", "DefaultIfNotExists"}
LANGUAGE_FILE_KEYS = {
    "Type", "File", "Entry", "Section", "Key", "Attribute", "XPath",
    "CaseSensitive", "TrimRight",
}
LIVE_MODE_KEYS = {"CopyApp"}
SERVICE_KEYS = {
    "Name", "Path", "Type", "User", "Display", "Dependencies",
    "Description", "IfExists",
}
INSTALLER_SECTIONS = {
    "CheckRunning", "CopyLocalFiles", "DirectoriesToPreserve",
    "DirectoriesToRemove", "DownloadFiles", "FilesToPreserve",
    "FilesToRemove", "Languages", "LegacyVersions",
    "MainDirectories", "OptionalComponents", "Source",
}
INSTALLER_SECTION_KEYS = {
    "CheckRunning": {"CloseEXE", "CloseName"},
    "CopyLocalFiles": {
        "CopyLocalFiles", "CopyFromRegPath", "CopyFromRegKey",
        "CopyFromRegRemoveDirectories", "CopyFromDirectory", "CopyToDirectory",
    },
    "MainDirectories": {
        "RemoveAppDirectory", "RemoveDataDirectory", "RemoveOtherDirectory",
    },
    "OptionalComponents": {
        "OptionalComponents", "MainSectionTitle", "MainSectionDescription",
        "OptionalSectionTitle", "OptionalSectionDescription",
        "OptionalSectionSelectedInstallType",
        "OptionalSectionNotSelectedInstallType",
        "OptionalSectionPreSelectedIfNonEnglishInstall",
        "OptionalSectionPreSelectedIfWindows32Bit",
        "OptionalSectionPreSelectedIfLessThanWindows",
        "OptionalSectionInstalledWhenSilent",
    },
    "Source": {"IncludeInstallerSource"},
    "LegacyVersions": {
        "Legacy32AppIDSuffix", "Legacy32AppNameSuffix",
        "Legacy32CutoffAppVersion", "Legacy32RemoveAppSubDirectory",
        "Legacy32CustomLegacyAppID", "LegacyOSAppIDSuffix",
        "LegacyOSAppNameSuffix", "LegacyOSCutoffOSVersion",
        "LegacyOSCutoffAppVersion", "LegacyOSCustomLegacyAppID",
    },
}
INSTALLER_LANGUAGES = set("""
ENGLISH ENGLISHGB AFRIKAANS ALBANIAN ARABIC ARMENIAN ASTURIAN BASQUE
BELARUSIAN BENGALI BOSNIAN BRETON BULGARIAN CATALAN CIBEMBA CORSICAN
CROATIAN CZECH DANISH DUTCH EFIK ESPERANTO ESTONIAN FARSI FILIPINO FINNISH
FRENCH GALICIAN GEORGIAN GERMAN GREEK HEBREW HINDI HUNGARIAN ICELANDIC
IGBO INDONESIAN IRISH ITALIAN JAPANESE KHMER KOREAN KURDISH LATVIAN
LITHUANIAN LUXEMBOURGISH MACEDONIAN MALAGASY MALAY MONGOLIAN NORWEGIAN
NORWEGIANNYNORSK PASHTO POLISH PORTUGUESE PORTUGUESEBR ROMANIAN RUSSIAN
SCOTSGAELIC SERBIAN SERBIANLATIN SESOTHO SIMPCHINESE SLOVAK SLOVENIAN
SPANISH SPANISHINTERNATIONAL SUNDANESE SWAHILI SWEDISH TAMIL TATAR THAI
TRADCHINESE TURKISH TWI UKRAINIAN UYGHUR UZBEK VIETNAMESE WELSH YORUBA ZULU
""".split())

_failures = 0
_release = False


def report(level, msg):
    global _failures
    if level == FAIL:
        _failures += 1
    print(f"{level} {msg}")


def gate(msg):
    """A gap that hangs or breaks a build: FAIL in release mode,
    WARN in normal mode."""
    if _release:
        report(FAIL, msg)
    else:
        report(WARN, msg + " (release mode: FAIL)")


def read_ini(path):
    parser = configparser.ConfigParser(strict=True, interpolation=None)
    parser.optionxform = str  # preserve key case
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        parser.read_file(fh)
    return parser


def section_of(parser, name):
    for s in parser.sections():
        if s.lower() == name.lower():
            return s
    return None


def get(parser, section, key):
    s = section_of(parser, section)
    if s is None:
        return None
    for k, v in parser.items(s):
        if k.lower() == key.lower():
            return v.strip()
    return None


def raw_items(parser, section):
    return parser.items(section, raw=True)


def safe_relative_path(value, allow_root=False, allow_wildcards=False):
    """Reject rooted paths and traversal in package-relative INI paths."""
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = value.strip().replace("/", "\\")
    drive, _tail = ntpath.splitdrive(normalized)
    if (drive or normalized.startswith("\\") or "\x00" in normalized
            or ":" in normalized
            or (not allow_wildcards and any(ch in normalized for ch in "*?"))):
        return False
    parts = normalized.split("\\")
    if any(part in ("", ".", "..") for part in parts):
        return False
    if "<ROOT>" in parts and (not allow_root or parts[0] != "<ROOT>"):
        return False
    return True


def check_numbered_entries(numbers, label, maximum=None):
    if not numbers:
        return
    ordered = sorted(numbers)
    if ordered != list(range(1, ordered[-1] + 1)):
        report(FAIL, f"{label} entries must be consecutive")
    if maximum is not None and ordered[-1] > maximum:
        report(FAIL, f"{label} entries may not exceed {maximum}")


def validate_launcher_keys(parser):
    """Reject keys that PAL silently ignores in sections with fixed keys."""
    for section in parser.sections():
        allowed = None
        patterns = ()
        if section == "Launch":
            allowed = LAUNCH_KEYS
            patterns = (r"WaitForEXE[1-9]\d*",)
        elif section == "Activate":
            allowed = ACTIVATE_KEYS
        elif re.fullmatch(r"FileWrite[1-9]\d*", section):
            allowed = FILE_WRITE_KEYS
        elif section == "Language":
            allowed = LANGUAGE_KEYS
        elif section == "LanguageFile":
            allowed = LANGUAGE_FILE_KEYS
        elif section == "LiveMode":
            allowed = LIVE_MODE_KEYS
        elif re.fullmatch(r"Service[1-9]\d*", section):
            allowed = SERVICE_KEYS
        if allowed is None:
            continue  # These sections use documented arbitrary key names.
        for key, _value in raw_items(parser, section):
            if key not in allowed and not any(
                    re.fullmatch(pattern, key) for pattern in patterns):
                report(FAIL, f"[{section}] key {key!r} is not a documented "
                              "key (docs/04)")


def download_key_allowed(key):
    static = {
        "AdditionalInstallSize", "DownloadURL", "DownloadKnockURL",
        "DownloadName", "DownloadFilename", "DownloadSHA256", "DownloadTo",
        "DownloadInnoExtractTo", "DownloadInnoExtractFrom",
        "DownloadCachedByPAc", "DoubleExtractFilename",
        "CustomCodeUses7zip", "UseLightweight7Zip",
    }
    numbered = (
        r"AdvancedExtract(?:[1-9]|10)(?:To|Filter)",
        r"DoubleExtract(?:[1-9]|10)(?:To|Filter)",
        r"Download2(?:URL|KnockURL|Name|Filename|SHA256|To|"
        r"InnoExtractTo|InnoExtractFrom|CachedByPAc|AdditionalInstallSize)",
        r"Download2AdvancedExtract(?:[1-9]|10)(?:To|Filter)",
        r"Download2DoubleExtractFilename",
        r"Download2DoubleExtract(?:[1-9]|10)(?:To|Filter)",
    )
    return key in static or any(re.fullmatch(pattern, key)
                                for pattern in numbered)


def installer_key_allowed(section, key):
    if section == "Languages":
        return key in INSTALLER_LANGUAGES
    if section == "DirectoriesToPreserve":
        return re.fullmatch(r"PreserveDirectory[1-9]\d*", key) is not None
    if section == "DirectoriesToRemove":
        return re.fullmatch(r"RemoveDirectory[1-9]\d*", key) is not None
    if section == "FilesToPreserve":
        return re.fullmatch(r"PreserveFile[1-9]\d*", key) is not None
    if section == "FilesToRemove":
        return re.fullmatch(r"RemoveFile[1-9]\d*", key) is not None
    if section == "OptionalComponents":
        return (key in INSTALLER_SECTION_KEYS[section]
                or re.fullmatch(r"Optional(?:Directory|File)[1-9]\d*", key)
                is not None)
    if section == "DownloadFiles":
        return download_key_allowed(key)
    allowed = INSTALLER_SECTION_KEYS.get(section)
    return allowed is not None and key in allowed


def validate_installer_ini(parser):
    """Validate installer.ini sections, keys, path safety, and list structure."""
    for section in parser.sections():
        if section not in INSTALLER_SECTIONS:
            report(FAIL, f"installer.ini section [{section}] is not a documented "
                         "section (docs/02)")
            continue
        for key, _value in raw_items(parser, section):
            if not installer_key_allowed(section, key):
                report(FAIL, f"[{section}] key {key!r} is not documented "
                             "(docs/02)")

    section_names = set(parser.sections())
    if section_names.issubset(INSTALLER_SECTIONS):
        report(OK, "installer.ini sections all documented")

    for section, pattern, label, maximum in (
        ("OptionalComponents", r"OptionalDirectory([1-9]\d*)",
         "OptionalDirectory", None),
        ("OptionalComponents", r"OptionalFile([1-9]\d*)",
         "OptionalFile", None),
        ("DirectoriesToPreserve", r"PreserveDirectory([1-9]\d*)",
         "PreserveDirectory", 10),
        ("DirectoriesToRemove", r"RemoveDirectory([1-9]\d*)",
         "RemoveDirectory", 10),
        ("FilesToPreserve", r"PreserveFile([1-9]\d*)",
         "PreserveFile", 10),
        ("FilesToRemove", r"RemoveFile([1-9]\d*)",
         "RemoveFile", 10),
    ):
        numbers = []
        if section in section_names:
            for key, value in raw_items(parser, section):
                match = re.fullmatch(pattern, key)
                if match:
                    numbers.append(int(match.group(1)))
                    allow_wildcards = section in {"FilesToPreserve",
                                                  "FilesToRemove"} \
                        or (section == "OptionalComponents"
                            and key.startswith("OptionalFile"))
                    if not safe_relative_path(value,
                                              allow_wildcards=allow_wildcards):
                        report(FAIL, f"{key} must be a safe relative path")
        check_numbered_entries(numbers, label, maximum)

    if "Languages" in section_names:
        languages = dict(raw_items(parser, "Languages"))
        if languages.get("ENGLISH", "").lower() != "true":
            report(FAIL, "[Languages] requires ENGLISH=true")
        for key, value in languages.items():
            if value.lower() not in {"true", "false"}:
                report(FAIL, f"[Languages] {key} must be true or false")

    if "OptionalComponents" in section_names:
        optional = dict(raw_items(parser, "OptionalComponents"))
        if optional.get("OptionalComponents", "").lower() == "true":
            if not any(re.fullmatch(r"Optional(?:Directory|File)[1-9]\d*", key)
                       for key in optional):
                report(FAIL, "[OptionalComponents] requires OptionalDirectory "
                             "or OptionalFile entries")

    if "DownloadFiles" in section_names:
        downloads = dict(raw_items(parser, "DownloadFiles"))
        for key, value in downloads.items():
            if key.endswith(("URL", "KnockURL")):
                if not value.strip():
                    report(FAIL, f"{key} cannot be empty")
                    continue
                try:
                    parsed = urlsplit(value)
                    port = parsed.port
                except ValueError:
                    parsed = None
                    port = None
                if (parsed is None or parsed.scheme.lower() != "https"
                        or not parsed.hostname or parsed.username is not None
                        or parsed.password is not None):
                    report(FAIL, f"{key} must be an HTTPS URL")
                elif port is not None and not 1 <= port <= 65535:
                    report(FAIL, f"{key} has an invalid HTTPS port")
            if key.endswith("SHA256"):
                if re.fullmatch(r"[0-9A-Fa-f]{64}", value) is None:
                    report(FAIL, f"{key} must be a 64-character SHA-256")

        for prefix in ("", "Download2"):
            download_prefix = prefix or "Download"
            url_key = f"{download_prefix}URL"
            hash_key = f"{download_prefix}SHA256"
            if downloads.get(url_key) and not downloads.get(hash_key):
                report(FAIL, f"{url_key} requires a 64-character {hash_key}")
            if downloads.get(hash_key) and not downloads.get(url_key):
                report(FAIL, f"{hash_key} requires {url_key}")
            destination_keys = (
                f"{download_prefix}To",
                f"{download_prefix}InnoExtractTo",
                f"{download_prefix}InnoExtractFrom",
            )
            for key in destination_keys:
                if key in downloads and not safe_relative_path(downloads[key]):
                    report(FAIL, f"{key} must be a safe relative path")
            extract_specs = (
                (f"{prefix}AdvancedExtract", "AdvancedExtract"),
                (f"{prefix}DoubleExtract", "DoubleExtract"),
            )
            for key, value in downloads.items():
                if prefix and not key.startswith(prefix):
                    continue
                base_key = key[len(prefix):] if prefix else key
                match = re.fullmatch(r"(AdvancedExtract|DoubleExtract)"
                                     r"([1-9]\d*)(To|Filter)", base_key)
                if not match:
                    continue
                kind, number, part = match.groups()
                if part == "To" and not safe_relative_path(
                        value, allow_root=True):
                    report(FAIL, f"{key} must be a safe relative path")
            for stem, label in extract_specs:
                nums = set()
                for key in downloads:
                    match = re.fullmatch(re.escape(stem)
                                         + r"([1-9]\d*)(?:To|Filter)", key)
                    if match:
                        nums.add(int(match.group(1)))
                check_numbered_entries(nums, f"{prefix}{label}", 10)
                for number in nums:
                    to_key = f"{stem}{number}To"
                    filter_key = f"{stem}{number}Filter"
                    to_present = to_key in downloads
                    filter_present = filter_key in downloads
                    if to_present != filter_present:
                        report(FAIL, f"{to_key} and {filter_key} must be paired")
                    elif to_present and (
                            not downloads[to_key].strip()
                            or not downloads[filter_key].strip()):
                        report(FAIL, f"{to_key} and {filter_key} cannot be empty")
            inno_to_key = f"{download_prefix}InnoExtractTo"
            inno_from_key = f"{download_prefix}InnoExtractFrom"
            if inno_from_key in downloads and inno_to_key not in downloads:
                report(FAIL, f"{download_prefix}InnoExtractFrom requires "
                             f"{download_prefix}InnoExtractTo")
            has_extraction = any(
                key.startswith(prefix + "AdvancedExtract")
                or key.startswith(prefix + "DoubleExtract")
                or key in {inno_to_key, inno_from_key}
                for key in downloads
            )
            if has_extraction and not downloads.get(url_key):
                report(FAIL, f"extraction keys require {url_key}")
            if (f"{download_prefix}To" in downloads
                    and not downloads.get(url_key)):
                report(FAIL, f"{download_prefix}To requires {url_key}")
            if downloads.get(f"{download_prefix}To") and any(
                    downloads.get(key) for key in downloads
                    if key.startswith(prefix + "AdvancedExtract")
                    or key.startswith(prefix + "DoubleExtract")
                    or key == f"{download_prefix}InnoExtractTo"):
                report(FAIL, f"{download_prefix}To cannot be combined with "
                             "extraction keys")

    rdd = get(parser, "MainDirectories", "RemoveDataDirectory")
    if rdd and rdd.lower() == "true":
        report(FAIL, "installer.ini sets RemoveDataDirectory=true "
                     "— upgrades would delete user Data")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------
# Output-name check (the builder appends a language suffix, e.g.
# _English, to single-language builds — docs/24, failure class 10)
# ------------------------------------------------------------------

def classify_output_name(appid, display_version, filename):
    """Return (kind, canonical_name). kind is one of: canonical,
    online, language, bad."""
    base = f"{appid}_{display_version}"
    canonical = f"{base}.paf.exe"
    if filename == canonical:
        return "canonical", canonical
    if filename == f"{base}_online.paf.exe":
        return "online", canonical
    m = re.fullmatch(re.escape(base) + r"_([A-Za-z]+)\.paf\.exe", filename)
    if m:
        return "language", canonical
    return "bad", canonical


def run_output_check(target, appid, display_version, rename):
    if os.path.isdir(target):
        files = sorted(f for f in os.listdir(target)
                       if f.lower().endswith(".paf.exe"))
        paths = [os.path.join(target, f) for f in files]
    elif os.path.isfile(target):
        paths = [target]
    else:
        report(FAIL, f"--check-output target not found: {target}")
        return
    if not paths:
        report(FAIL, f"no .paf.exe found in {target}")
        return
    for path in paths:
        name = os.path.basename(path)
        kind, canonical = classify_output_name(appid, display_version, name)
        if kind in ("canonical", "online"):
            report(OK, f"output name is the documented name: {name}")
        elif kind == "language":
            if rename:
                dest = os.path.join(os.path.dirname(path), canonical)
                if os.path.exists(dest):
                    report(FAIL, f"cannot rename {name}: {canonical} "
                                 "already exists")
                else:
                    os.rename(path, dest)
                    report(OK, f"renamed language-suffixed output "
                               f"{name} -> {canonical}")
            else:
                gate(f"output name {name} carries a language suffix; "
                     f"the documented name is {canonical} — rename it "
                     "or rerun with --rename-output")
        else:
            report(FAIL, f"output name {name} is not the documented "
                         f"name {canonical}")


# ------------------------------------------------------------------
# PE icon frames vs .ico frames (read-back check)
# ------------------------------------------------------------------

def _u16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def pe_icon_frames(path):
    """Image payloads of the first RT_GROUP_ICON in a PE file, as a
    list of (width, height, bitcount, sha256). Raises ValueError on
    a file that is not a PE or carries no icon group."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:2] != b"MZ":
        raise ValueError("not a PE file (no MZ header)")
    pe_off = _u32(data, 0x3C)
    if data[pe_off:pe_off + 4] != b"PE\0\0":
        raise ValueError("not a PE file (no PE signature)")
    coff = pe_off + 4
    nsec = _u16(data, coff + 2)
    opt_size = _u16(data, coff + 16)
    opt = coff + 20
    magic = _u16(data, opt)
    dd_base = opt + (112 if magic == 0x20B else 96)
    rsrc_rva = _u32(data, dd_base + 2 * 8)
    if not rsrc_rva:
        raise ValueError("PE has no resource directory")
    sections = []
    soff = opt + opt_size
    for i in range(nsec):
        s = soff + i * 40
        vsize, vaddr = _u32(data, s + 8), _u32(data, s + 12)
        raw_size, raw_ptr = _u32(data, s + 16), _u32(data, s + 20)
        sections.append((vaddr, max(vsize, raw_size), raw_ptr))

    def rva2off(rva):
        for vaddr, span, raw_ptr in sections:
            if vaddr <= rva < vaddr + span:
                return raw_ptr + (rva - vaddr)
        raise ValueError("resource RVA is outside every section")

    res_off = rva2off(rsrc_rva)
    entries = {}  # (type, name, lang) -> (data_rva, size)

    def walk(dir_rel, key):
        doff = res_off + dir_rel
        count = _u16(data, doff + 12) + _u16(data, doff + 14)
        for i in range(count):
            e = doff + 16 + i * 8
            ident = _u32(data, e) & 0x7FFFFFFF
            val = _u32(data, e + 4)
            if val & 0x80000000:
                walk(val & 0x7FFFFFFF, key + (ident,))
            else:
                dent = res_off + val
                entries[key + (ident,)] = (_u32(data, dent),
                                           _u32(data, dent + 4))

    walk(0, ())
    groups = [k for k in entries if k[0] == 14]  # RT_GROUP_ICON
    if not groups:
        raise ValueError("PE carries no RT_GROUP_ICON resource")
    gkey = sorted(groups)[0]
    goff = rva2off(entries[gkey][0])
    count = _u16(data, goff + 4)
    frames = []
    for i in range(count):
        e = goff + 6 + i * 14
        w = data[e] or 256
        h = data[e + 1] or 256
        bitcount = _u16(data, e + 6)
        size = _u32(data, e + 8)
        nid = _u16(data, e + 12)
        icons = [k for k in entries if k[0] == 3 and k[1] == nid]
        if not icons:
            raise ValueError(f"RT_ICON {nid} missing for group frame")
        ioff = rva2off(entries[sorted(icons)[0]][0])
        payload = data[ioff:ioff + size]
        frames.append((w, h, bitcount,
                       hashlib.sha256(payload).hexdigest()))
    return frames


def ico_frames(path):
    """Image payloads of an .ico file, same shape as pe_icon_frames."""
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 6 or _u16(data, 0) != 0 or _u16(data, 2) != 1:
        raise ValueError("not an .ico file")
    count = _u16(data, 4)
    frames = []
    for i in range(count):
        e = 6 + i * 16
        w = data[e] or 256
        h = data[e + 1] or 256
        bitcount = _u16(data, e + 6)
        size = _u32(data, e + 8)
        off = _u32(data, e + 12)
        frames.append((w, h, bitcount,
                       hashlib.sha256(data[off:off + size]).hexdigest()))
    return frames


# ------------------------------------------------------------------
# Read-back checks on a built .paf.exe / an extracted built tree
# ------------------------------------------------------------------

def built_tree_checks(xdir, banner_path):
    """Checks on the extracted form of a built .paf.exe."""
    bmp = os.path.join(xdir, "$PLUGINSDIR", "modern-wizard.bmp")
    if not os.path.exists(bmp):
        report(FAIL, "extracted installer has no "
                     "$PLUGINSDIR/modern-wizard.bmp — the custom "
                     "banner did not compile in (the wizard strips "
                     "tree-side branding sources; docs/21 trap 1)")
    elif banner_path:
        if not os.path.exists(banner_path):
            report(FAIL, f"--banner file not found: {banner_path}")
        elif sha256_of(bmp) == sha256_of(banner_path):
            report(OK, "compiled $PLUGINSDIR/modern-wizard.bmp hash "
                       "equals the source banner hash")
        else:
            report(FAIL, "compiled $PLUGINSDIR/modern-wizard.bmp hash "
                         "differs from the source banner — the built "
                         "installer carries a different banner")
    else:
        report(OK, f"compiled banner present "
                   f"(sha256 {sha256_of(bmp)[:16]}…)")
        report(WARN, "no --banner given; banner identity not proven")

    appinfo = os.path.join(xdir, "App", "AppInfo", "appinfo.ini")
    if not os.path.exists(appinfo):
        report(FAIL, "built file payload has no App/AppInfo/appinfo.ini")

    inst_path = os.path.join(xdir, "App", "AppInfo", "installer.ini")
    if os.path.exists(inst_path):
        try:
            inst = read_ini(inst_path)
            rdd = get(inst, "MainDirectories", "RemoveDataDirectory")
            if rdd and rdd.lower() == "true":
                report(FAIL, "built installer.ini sets "
                             "RemoveDataDirectory=true — upgrades "
                             "would delete user Data")
            else:
                report(OK, "built installer.ini keeps Data on upgrade")
        except configparser.Error as exc:
            report(FAIL, f"built installer.ini does not parse: {exc}")
    else:
        report(OK, "built file has no installer.ini — Data is "
                   "preserved on upgrade by default (docs/02)")


def run_check_built(paf_path, banner_path, sevenzip):
    seven = (sevenzip or shutil.which("7z") or shutil.which("7za")
             or shutil.which("7zz"))
    if not seven:
        report(FAIL, "7-Zip not found (pass --sevenzip or put 7z, "
                     "7za, or 7zz on PATH); the read-back check "
                     "extracts with 7-Zip")
        return
    tmp = tempfile.mkdtemp(prefix="paf-readback-")
    try:
        proc = subprocess.run(
            [seven, "x", "-y", f"-o{tmp}", paf_path],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode != 0:
            report(FAIL, f"7-Zip could not extract {paf_path}")
            return
        report(OK, f"built file extracts: {os.path.basename(paf_path)}")
        built_tree_checks(tmp, banner_path)
        ico = os.path.join(tmp, "App", "AppInfo", "appicon.ico")
        if not os.path.exists(ico):
            report(FAIL, "built file payload has no "
                         "App/AppInfo/appicon.ico")
            return
        try:
            pe = pe_icon_frames(paf_path)
            ic = ico_frames(ico)
        except (ValueError, struct.error) as exc:
            report(FAIL, f"icon read-back failed: {exc}")
            return
        ico_by_key = {(w, h, b): s for (w, h, b, s) in ic}
        missing = [f"{w}x{h}x{b}" for (w, h, b, s) in pe
                   if ico_by_key.get((w, h, b)) != s]
        if missing:
            report(FAIL, "PE icon frames do not match appicon.ico "
                         f"(mismatch: {', '.join(missing)})")
        else:
            report(OK, f"PE icon frames match appicon.ico "
                       f"({len(pe)} frame(s))")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------
# Tree check
# ------------------------------------------------------------------

def tree_check(root, no_launcher=False, launcher_mode="pal"):
    """Run the static tree checks. Returns (appid, display_version)
    for the output-name check, either of which may be None.
    With no_launcher, the package has no PAL launcher: [Control]
    Start names the payload exe directly and there is no
    App/AppInfo/Launcher directory, so the launcher checks are
    skipped and Start is checked against the tree instead."""
    folder = os.path.basename(root)
    appid = None
    display_version = None

    if not os.path.isdir(root):
        report(FAIL, f"not a directory: {root}")
        return None, None

    # ---------- appinfo.ini ----------
    appinfo_path = os.path.join(root, "App", "AppInfo", "appinfo.ini")
    if not os.path.exists(appinfo_path):
        report(FAIL, "App/AppInfo/appinfo.ini missing")
    else:
        try:
            info = read_ini(appinfo_path)
        except configparser.Error as exc:
            report(FAIL, f"appinfo.ini does not parse: {exc}")
            info = None
        if info is not None:
            if get(info, "Format", "Type") != "PortableApps.comFormat":
                report(FAIL, "[Format] Type must be PortableApps.comFormat")
            if get(info, "Format", "Version") != FORMAT_VERSION:
                report(FAIL, f"[Format] Version must be {FORMAT_VERSION} "
                             f"(found: {get(info, 'Format', 'Version')!r})")
            else:
                report(OK, "appinfo.ini [Format] Type/Version correct")

            for key in ("Name", "AppID", "Publisher", "Homepage",
                        "Category", "Description", "Language"):
                if not get(info, "Details", key):
                    report(FAIL, f"[Details] {key} missing or empty")
            appid = get(info, "Details", "AppID")
            custom_appid = (
                launcher_mode == "custom"
                and appid
                and appid.startswith(folder + "-")
                and re.fullmatch(r"[A-Za-z0-9._+-]+", appid) is not None
            )
            if appid and appid != folder and not custom_appid:
                report(FAIL, f"AppID {appid!r} does not equal the folder "
                             f"name {folder!r}")
            elif appid:
                if appid == folder:
                    report(OK, f"AppID matches folder name ({appid})")
                else:
                    report(OK, f"third-party AppID uses publisher suffix ({appid})")
            cat = get(info, "Details", "Category")
            if cat and cat not in CATEGORIES:
                report(FAIL, f"Category {cat!r} is not one of the 10 fixed values")
            desc = get(info, "Details", "Description") or ""
            if len(desc) > 512:
                report(FAIL, f"Description is {len(desc)} chars (max 512)")
            for s in info.sections():
                for k, v in info.items(s):
                    if '"' in v:
                        report(FAIL, f"double quote in appinfo value [{s}] {k}")
            pv = get(info, "Version", "PackageVersion") or ""
            if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", pv):
                report(OK, f"PackageVersion {pv} (4 numeric parts)")
            else:
                report(FAIL, f"PackageVersion {pv!r} is not exactly 4 numeric parts")
            display_version = get(info, "Version", "DisplayVersion")
            if not display_version:
                report(FAIL, "[Version] DisplayVersion missing")
            start = get(info, "Control", "Start")
            if no_launcher or launcher_mode == "custom":
                if not start:
                    report(FAIL, "[Control] Start missing (must name the "
                                 "launcher or payload executable)")
                elif not safe_relative_path(start):
                    report(FAIL, "[Control] Start must be a safe relative path")
                else:
                    target = os.path.join(root, *start.split("\\"))
                    if os.path.exists(target):
                        kind = ("custom launcher" if launcher_mode == "custom"
                                else "launcher-less payload")
                        report(OK, f"[Control] Start = {start} "
                                   f"({kind} exists)")
                    else:
                        report(FAIL, f"[Control] Start {start!r} names no "
                                     "file in the package tree")
            elif appid and start != f"{appid}.exe":
                report(FAIL, f"[Control] Start must be {appid}.exe (found: {start!r})")
            elif start:
                report(OK, f"[Control] Start = {start}")
            appinfo_dir = os.path.dirname(appinfo_path)
            if not os.path.exists(os.path.join(appinfo_dir, "appicon.ico")):
                gate("appicon.ico missing from App/AppInfo — the "
                     "wizard logs an error for the missing icon and "
                     "the unattended build can hang")
            for frame in ("appicon_16.png", "appicon_32.png"):
                if not os.path.exists(os.path.join(appinfo_dir, frame)):
                    gate(f"{frame} missing from App/AppInfo — the "
                         "wizard logs an error for each missing tree "
                         "piece and the unattended build can hang")
            icons = get(info, "Control", "Icons")
            if icons and icons.isdigit():
                have = [f for f in os.listdir(appinfo_dir)
                        if f.startswith("appicon_") and f.endswith(".png")]
                if len(have) < int(icons):
                    report(WARN, f"appicon PNG set incomplete ({len(have)} found) — "
                                 "see docs/01 for the required sizes")

    # ---------- Launcher INI ----------
    launcher_dir = os.path.join(root, "App", "AppInfo", "Launcher")
    if no_launcher:
        report(OK, "launcher-less package: no PAL launcher "
                   "(Start names the payload exe)")
    elif launcher_mode == "custom":
        report(OK, "custom launcher mode: PAL INI and launcher runtime "
                   "behavior are not validated")
    elif appid:
        launcher_path = os.path.join(launcher_dir, appid + ".ini")
        if os.path.isdir(launcher_dir):
            inis = [f for f in os.listdir(launcher_dir) if f.endswith(".ini")]
            if os.path.exists(launcher_path):
                report(OK, f"launcher INI named for the AppID ({appid}.ini)")
            else:
                report(FAIL, f"App/AppInfo/Launcher/{appid}.ini missing "
                             f"(found: {inis or 'none'}) — the file name must match the AppID")
                launcher_path = None
        else:
            report(FAIL, "App/AppInfo/Launcher directory missing")
            launcher_path = None
        if launcher_path:
            try:
                lc = read_ini(launcher_path)
            except configparser.Error as exc:
                report(FAIL, f"launcher INI does not parse: {exc}")
                lc = None
            if lc is not None:
                validate_launcher_keys(lc)
                for s in lc.sections():
                    base = re.match(r"^([A-Za-z]+?)(\d+)$", s)
                    if s in LAUNCHER_SECTIONS:
                        continue
                    if base and base.group(1) in LAUNCHER_NUMBERED:
                        continue
                    report(FAIL, f"launcher INI section [{s}] is not a documented "
                                 "PAL section — unknown sections fail silently (docs/04)")
                ls = section_of(lc, "Launch")
                if ls is None:
                    report(FAIL, "launcher INI has no [Launch] section")
                else:
                    prog = get(lc, "Launch", "ProgramExecutable")
                    if not prog:
                        report(FAIL, "[Launch] ProgramExecutable missing")
                    else:
                        if not safe_relative_path(prog):
                            report(FAIL, "ProgramExecutable must be a safe "
                                         f"relative path: {prog}")
                        else:
                            target = os.path.join(
                                root, "App",
                                *prog.replace("/", "\\").split("\\"))
                            if os.path.exists(target):
                                report(OK, f"ProgramExecutable target exists: {prog}")
                            else:
                                report(WARN, f"ProgramExecutable target not in the tree "
                                             f"yet: {prog}")
                    for path_key in (
                            "ProgramExecutable64",
                            "ProgramExecutableWhenParameters",
                            "ProgramExecutableWhenParameters64"):
                        path_value = get(lc, "Launch", path_key)
                        if path_value and not safe_relative_path(path_value):
                            report(FAIL, f"{path_key} must be a safe relative path: "
                                         f"{path_value}")
                act = section_of(lc, "Activate")

    # ---------- installer.ini ----------
    inst_path = os.path.join(root, "App", "AppInfo", "installer.ini")
    if os.path.exists(inst_path):
        try:
            inst = read_ini(inst_path)
        except configparser.Error as exc:
            report(FAIL, f"installer.ini does not parse: {exc}")
        else:
            validate_installer_ini(inst)

    # ---------- Layout ----------
    if not os.path.exists(os.path.join(root, "help.html")):
        gate("help.html missing from the package root — the wizard "
             "logs an error for each missing tree piece and the "
             "unattended build can hang")
    if not os.path.isdir(os.path.join(root, "Data")):
        report(FAIL, "Data directory missing")
    if not os.path.exists(os.path.join(root, "Other", "Source", "Readme.txt")):
        report(WARN, "Other/Source/Readme.txt missing")

    return appid, display_version


# ------------------------------------------------------------------
# Pinned-tool manifest checks
# ------------------------------------------------------------------

def pin_checks(args):
    manifest_path = args.manifest or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "tools-manifest.json")
    manifest = None
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, encoding="utf-8") as fh:
                manifest = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            report(FAIL, f"tools manifest does not parse: {exc}")
    elif args.installer_version or args.installer_sha256 \
            or args.launcher_version:
        gate(f"tools manifest not found at {manifest_path} — pins "
             "cannot be checked")

    def check_pin(label, given, want):
        if not given:
            return
        if want is None:
            report(WARN, f"{label}: the manifest records no value; "
                         "the pin cannot be checked")
        elif given.lower() == str(want).lower():
            report(OK, f"{label} matches the manifest pin ({want})")
        elif _release:
            report(FAIL, f"{label} is {given}; the manifest pin is "
                         f"{want} (tools-manifest.json)")
        else:
            report(WARN, f"{label} is {given}; the manifest pin is "
                         f"{want} (release mode: FAIL)")

    if manifest:
        check_pin("installer version pin", args.installer_version,
                  manifest.get("installer", {}).get("version"))
        check_pin("installer package SHA-256", args.installer_sha256,
                  manifest.get("installer", {}).get("packageSha256"))
        check_pin("launcher generator version pin", args.launcher_version,
                  manifest.get("launcherGenerator", {}).get("version"))


def main() -> int:
    global _release
    ap = argparse.ArgumentParser(
        prog="check-package.py",
        description="Shared PortableApps.com preflight: tree check, "
                    "release mode, output-name check, pinned-tool "
                    "checks, and the built-file read-back check.")
    ap.add_argument("path", nargs="?",
                    help="package tree folder (AppNamePortable)")
    ap.add_argument("--release", action="store_true",
                    help="release mode: build-breaking gaps FAIL")
    ap.add_argument("--no-launcher", action="store_true",
                    help="launcher-less package: [Control] Start names "
                         "the payload exe directly and there is no "
                         "App/AppInfo/Launcher directory")
    ap.add_argument("--launcher-mode", choices=("pal", "custom"),
                    default="pal",
                    help="pal (default) validates the PAL launcher; custom "
                         "checks metadata/layout but does not certify a "
                         "custom launcher")
    ap.add_argument("--manifest",
                    help="path to tools-manifest.json (default: the "
                         "one next to this script)")
    ap.add_argument("--installer-version",
                    help="PortableApps.com Installer version the "
                         "project pins; checked against the manifest")
    ap.add_argument("--installer-sha256",
                    help="SHA-256 of the pinned installer package; "
                         "checked against the manifest")
    ap.add_argument("--launcher-version",
                    help="Launcher Generator version the project "
                         "pins; checked against the manifest")
    ap.add_argument("--check-output", metavar="PATH",
                    help="built .paf.exe file, or the folder that "
                         "holds it; name-checked against the tree")
    ap.add_argument("--rename-output", action="store_true",
                    help="with --check-output: rename a "
                         "language-suffixed output to the documented "
                         "name")
    ap.add_argument("--check-built", metavar="FILE",
                    help="run the read-back check on a built .paf.exe")
    ap.add_argument("--check-extracted", metavar="DIR",
                    help="run the read-back checks on a folder a "
                         "built .paf.exe was extracted to")
    ap.add_argument("--banner",
                    help="source banner .bmp the compiled banner "
                         "must hash-match (read-back check)")
    ap.add_argument("--sevenzip",
                    help="path to 7z/7za (read-back extraction)")
    args = ap.parse_args()
    _release = args.release

    if args.rename_output and not args.check_output:
        ap.error("--rename-output needs --check-output")
    if args.no_launcher and args.launcher_mode != "pal":
        ap.error("--no-launcher cannot be combined with "
                 "--launcher-mode custom")
    if not args.path and not args.check_built \
            and not args.check_extracted:
        ap.error("give a package tree path, --check-built, or "
                 "--check-extracted")
    if args.check_output and not args.path:
        ap.error("--check-output needs the package tree path "
                 "(AppID and DisplayVersion come from appinfo.ini)")

    appid = display_version = None
    if args.path:
        root = args.path.rstrip("/\\")
        appid, display_version = tree_check(
            root, args.no_launcher, args.launcher_mode)
    pin_checks(args)
    if args.check_output:
        if appid and display_version:
            run_output_check(args.check_output, appid,
                             display_version, args.rename_output)
        else:
            report(FAIL, "output check needs AppID and DisplayVersion "
                         "from a readable appinfo.ini")
    if args.check_built:
        run_check_built(args.check_built, args.banner, args.sevenzip)
    if args.check_extracted:
        built_tree_checks(args.check_extracted, args.banner)

    print()
    print("RESULT:", "FAIL — fix the FAIL lines above" if _failures
          else "PASS (warnings are advisory)")
    return 1 if _failures else 0


if __name__ == "__main__":
    sys.exit(main())
