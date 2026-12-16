#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Build and verify regular image files. Never access a TV or a disk device.

Target:

  kant-m   2017 Samsung Frame / T-KTMAKUC 1410.1 / Tizen 3.0 / Linux 4.1.10
           (default; physically validated target)

Variant:

  dropbear  UEP patch + SSH dropbear root from p2 (default and validated)
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
PAYLOAD = REPO / 'payload'

TARGETS = {
    "kant-m": {"dropbear": "kant-m-dropbear",
               "cave": "kant-m", "trigger": "kant-m"},
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', default='dropbear', choices=['dropbear'])
    parser.add_argument('--target', default='kant-m', choices=TARGETS)
    parser.add_argument('--authorized-keys', default=str(Path.home() / '.ssh' / 'id_ed25519.pub'),
                        help='operator public key (default ~/.ssh/id_ed25519.pub)')
    parser.add_argument('--dropbear-port', type=int, default=22)
    parser.add_argument('--out-dir', type=Path, default=REPO / 'out')
    args = parser.parse_args()
    target = TARGETS[args.target]
    if not 1 <= args.dropbear_port <= 65535:
        parser.error('--dropbear-port must be in 1..65535')
    if not (PAYLOAD / 'dropbearmulti').is_file():
        parser.error(f'missing {PAYLOAD / "dropbearmulti"}')
    if not Path(args.authorized_keys).is_file():
        parser.error(f'authorized key not found: {args.authorized_keys}')
    output = args.out_dir.resolve() / f"{args.target}-{args.variant}"
    if output.is_dir():
        shutil.rmtree(output)
    elif output.exists():
        output.unlink()
    output.mkdir(parents=True, exist_ok=False)
    stage, assembly, cave, p1, p2, usb = [output / name for name in
        ('stage.bin', 'stage.S', 'cave.bin', 'p1.img', 'p2.img', 'usb.img')]
    commands = []

    def run(script, *options):
        command = [sys.executable, str(TOOLS / script), *map(str, options)]
        commands.append([script, *map(str, options)])
        subprocess.run(command, check=True)

    common = ['--out', stage, '--keep-asm', assembly]
    run('build_kernel_stage_kant.py', *common, '--profile', target[args.variant])
    run('build_cave_blob_kant.py', '--profile', target['cave'],
        '--payload', stage, '--out', cave)
    run('build_trigger_kant.py', '--profile', target['trigger'],
        '--cave-blob', cave, '--out', p1)
    run('verify_trigger_kant.py', p1, '--cave-blob', cave,
        '--profile', target['trigger'])
    run('make_dropbear_volume.py', '--out', p2,
        '--dropbear', PAYLOAD / 'dropbearmulti',
        '--authorized-keys', args.authorized_keys,
        '--stage1', PAYLOAD / 'stage1.sh',
        '--parseinfo', PAYLOAD / 'parseinfo.sh',
        '--port', args.dropbear_port)
    run('build_usb_kant.py', '--p1', p1, '--p2', p2, '--out', usb,
        '--p2-type', '0x0e')
    files = {}
    for path in (stage, assembly, cave, p1, p2, usb):
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        files[path.name] = {'bytes': path.stat().st_size, 'sha256': digest.hexdigest()}
    (output / 'manifest.json').write_text(json.dumps({
        'target': args.target, 'variant': args.variant,
        'authorized_keys': args.authorized_keys,
        'dropbear_port': args.dropbear_port,
        'verification': 'static image verification only', 'files': files,
        'commands': commands}, indent=2) + '\n')
    print(f'Build complete: {usb}')


if __name__ == '__main__':
    main()
