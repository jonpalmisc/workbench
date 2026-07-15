#!/usr/bin/env python3

import argparse
import os
import re
import subprocess
import sys

OTOOL_LINE = re.compile(r"^\t(?P<path>.+?) \(compatibility version ")


def linked_libraries(binary):
    out = subprocess.run(
        ["otool", "-L", binary], check=True, capture_output=True, text=True
    ).stdout

    paths = []
    for line in out.splitlines()[1:]:
        m = OTOOL_LINE.match(line)
        if m:
            paths.append(m.group("path"))

    return paths


def is_libr(path):
    return os.path.isabs(path) and os.path.basename(path).startswith("libr_")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary", help="Mach-O binary to patch")
    ap.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="print the install_name_tool commands without running them",
    )
    args = ap.parse_args()

    changes = [
        (old, "@executable_path/../lib/" + os.path.basename(old))
        for old in linked_libraries(args.binary)
        if is_libr(old)
    ]

    if not changes:
        print("No absolute libr_* paths found; nothing to do.")
        return

    command = ["install_name_tool"]
    for old, new in changes:
        print(f"{old} -> {new}")
        command += ["-change", old, new]
    command.append(args.binary)

    if args.dry_run:
        print("\nWould run:\n  " + " ".join(command))
        return

    subprocess.run(command, check=True)
    print(f"\nPatched {len(changes)} path(s) in {args.binary}.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"error: {' '.join(e.cmd)} failed with status {e.returncode}")
