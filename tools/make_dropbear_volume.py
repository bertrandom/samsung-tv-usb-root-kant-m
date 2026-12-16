#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Build the FAT16 payload partition (p2) for the dropbear SSH variant.

Files written to p2:

    dropbearmulti       static ARM EABI5 soft-float dropbear 2022.83, root's
                        allowlist patched to /opt/etc/dropbear/authorized_keys
    authorized_keys     operator public key(s)
    stage1.sh           idempotent bootstrap run by the kernel stage
    parseinfo.sh        optional AT-HUB.service persistence anchor

FAT16 on purpose: the Linux vfat driver rejects FAT32 volumes with fewer than
65 525 clusters.  Uses mtools (`mformat`/`mcopy`), which is the only host
dependency; no mkfs.vfat / root is needed.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--size-mb", type=int, default=64)
    ap.add_argument("--dropbear", required=True)
    ap.add_argument("--authorized-keys", required=True)
    ap.add_argument("--stage1", required=True)
    ap.add_argument("--parseinfo")
    ap.add_argument("--port", type=int, default=22)
    ap.add_argument("--label", default="PAYLOAD")
    a = ap.parse_args()

    if not 1 <= a.port <= 65535:
        sys.exit("--port must be in 1..65535")

    for tool in ("mformat", "mcopy", "mdir"):
        if not shutil.which(tool):
            sys.exit(f"missing {tool} (install mtools)")

    for src in (a.dropbear, a.authorized_keys, a.stage1):
        if not os.path.isfile(src):
            sys.exit(f"missing payload file: {src}")

    if os.path.exists(a.out):
        os.remove(a.out)
    sectors = a.size_mb * 1024 * 1024 // 512
    # mformat -C creates the image, -T total sectors, -v volume label.
    run(["mformat", "-i", a.out, "-C", "-T", str(sectors), "-v", a.label, "::"])

    with tempfile.TemporaryDirectory(prefix="dropbear-payload-") as td:
        def port_file(src, name):
            if a.port == 22:
                return src
            text = Path(src).read_text()
            old = 'PORT="${DROPBEAR_PORT:-22}"'
            if old not in text:
                sys.exit(f"{src}: default port assignment not found")
            patched = os.path.join(td, name)
            Path(patched).write_text(
                text.replace(old, f'PORT="${{DROPBEAR_PORT:-{a.port}}}"'))
            return patched

        files = [
            (a.dropbear, "dropbearmulti"),
            (a.authorized_keys, "authorized_keys"),
            (port_file(a.stage1, "stage1.sh"), "stage1.sh"),
        ]
        if a.parseinfo:
            files.append((port_file(a.parseinfo, "parseinfo.sh"), "parseinfo.sh"))
        for src, dst in files:
            run(["mcopy", "-i", a.out, "-o", "-n", os.path.abspath(src), f"::{dst}"])

    run(["mdir", "-i", a.out, "-/"])
    print(f"wrote {a.out}: {os.path.getsize(a.out)} bytes, FAT16, "
          f"{len(files)} files")


if __name__ == "__main__":
    main()
