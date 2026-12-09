#!/usr/bin/env bash
# new-package.sh — scaffold a new PortableApps.com package from the
# PafDev template (templates/MinimalAppPortable).
#
# Usage:
#   ./new-package.sh <AppName> [destination-dir]
#
# Creates <destination>/<AppName>Portable/ with the folder, the App
# subfolder, and both AppNamePortable.ini files renamed, and the app
# name substituted throughout appinfo.ini, the launcher INI, and
# help.html. You still must: add the base app's binaries, the icons
# (docs/01 §3), fix the metadata (Publisher/Homepage/Category/
# Description/license) and the launcher INI's registry/%APPDATA%
# paths to match your app's real traces (docs/07).
#
# Example:
#   ./new-package.sh MyApp ~/portable-dev
set -euo pipefail

NAME="${1:-}"
DEST="${2:-.}"
if [ -z "$NAME" ]; then
    echo "Usage: $0 <AppName> [destination-dir]" >&2
    exit 2
fi
case "$NAME" in
    *[!A-Za-z0-9]*)
        echo "AppName must be alphanumeric (it becomes the AppID prefix): $NAME" >&2
        exit 2 ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$SCRIPT_DIR/../templates/MinimalAppPortable"
case "$DEST" in
    /*|[A-Za-z]:/*) ;;
    *) DEST="./$DEST" ;;
esac
OUT="$DEST/${NAME}Portable"

# Create the parent first, then atomically claim the output directory. This
# closes the check-then-copy race and never merges into an existing package.
mkdir -p -- "$DEST"
if ! mkdir -- "$OUT"; then
    echo "Cannot create output folder (it exists or the parent is unwritable): $OUT" >&2
    exit 1
fi
cp -R -- "$SRC"/. "$OUT"/

# Renames: App subfolder, launcher INI, user-config example INI.
[ -d "$OUT/App/AppName" ] && mv -- "$OUT/App/AppName" "$OUT/App/$NAME"
[ -f "$OUT/App/AppInfo/Launcher/AppNamePortable.ini" ] && \
    mv -- "$OUT/App/AppInfo/Launcher/AppNamePortable.ini" \
       "$OUT/App/AppInfo/Launcher/${NAME}Portable.ini"
[ -f "$OUT/Other/Source/AppNamePortable.ini" ] && \
    mv -- "$OUT/Other/Source/AppNamePortable.ini" \
       "$OUT/Other/Source/${NAME}Portable.ini"

# Substitute the name in text files. Longer token first.
find "$OUT" -type f \( -name '*.ini' -o -name '*.html' -o -name '*.txt' -o -name '*.nsh' \) -print0 |
while IFS= read -r -d '' f; do
    sed -i \
        -e "s/AppNamePortable/${NAME}Portable/g" \
        -e "s/AppName/$NAME/g" \
        "$f"
done

echo "Created $OUT"
echo "Next: add binaries to App/$NAME/, add icons to App/AppInfo/ (docs/01 §3),"
echo "fix appinfo.ini metadata (including a publisher/username AppID suffix"
echo "for third-party packages), and set the launcher INI's registry and"
echo "%APPDATA% paths from your trace of the real app (docs/07)."
echo "Validate any time with: python3 tools/check-package.py \"$OUT\""
echo "If this run stops partway, inspect the new folder before retrying."
