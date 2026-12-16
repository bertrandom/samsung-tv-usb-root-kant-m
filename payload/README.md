# Payload

This directory holds the static dropbear payload carried over from
[Luminger/samsung-tv-usb-root](https://github.com/Luminger/samsung-tv-usb-root)
under its upstream licenses (`Dropbear.txt`, `musl.txt`, `GPL-2.0.txt`).

| file | purpose |
|---|---|
| `dropbearmulti` | static ARM EABI5 soft-float dropbear 2022.83, stripped, root allowlist patched to `/opt/etc/dropbear/authorized_keys` |
| `dropbear-authorized-keys-opt.patch` | upstream source patch for the `/opt` allowlist path |
| `stage1.sh` | p2 bootstrap sourced by the kernel command: installs dropbear to `/opt/bin`, generates host keys, starts SSH on `0.0.0.0:22` |
| `parseinfo.sh` | optional persistence anchor for the stock `AT-HUB.service` |

The kernel-stage dropbear profile embeds a small `/bin/bash -c` command that
mounts `/dev/sda2` at `/mnt` and sources `stage1.sh`; see
`tools/build_kernel_stage_kant.py`.

## Why this transfers to Kant-M

The binary prefers root's key allowlist from `/opt/etc/dropbear/authorized_keys`
(patched) because `/root` is on a read-only VDFS rootfs. Kant-M mounts `/opt`
from `/dev/mmcblk0p21` (VDFS, read-write, exec-capable) and has the same
`AT-HUB.service -> /opt/etc/parseinfo.sh` anchor, and its userspace is ARMv7
Linux 4.1.10, so the static soft-float binary runs unchanged.

Host keys are **not** pre-generated (no `qemu-arm` on the build host). `stage1.sh`
runs the shipped `dropbearkey` applet on the TV once and preserves the keys
under `/opt/etc/dropbear`.

`stage1.sh` also writes progress markers (`KANTKM-A-START`, `KANTKM-B-COPY`,
`KANTKM-C-EXEC`, `KANTKM-D-OPEN`) into the unused MBR gap of the stick, detaches
p1 so the media scanner cannot re-fire the exploit on the same boot, and starts
`dropbearmulti dropbear` directly in the background with `-s -g` (key-only,
root) on port 22. It does not install a systemd unit. `parseinfo.sh` is carried
on p2 as an optional operator persistence anchor for the same-boot RAM UEP
patch; it is not invoked automatically by `stage1.sh`.

## Build a dropbear image

The default build is the Kant-M dropbear image:

```sh
uv sync
uv run python tools/build.py --authorized-keys ~/.ssh/id_ed25519.pub
```

`--target kant-m` and `--variant dropbear` are the defaults. Output
`out/kant-m-dropbear/usb.img`: p1 exFAT trigger + p2 FAT16 payload. After
cold-booting with the stick inserted:

```sh
ssh -i ~/.ssh/id_ed25519 root@TV_IP
```

The stick is required on each cold boot: the kernel UEP patch and injected
chain are volatile. Remove the stick once the shell is established.
