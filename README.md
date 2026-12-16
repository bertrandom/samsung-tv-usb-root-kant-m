# samsung-tv-usb-root-kant-m

Kant-M port of [Luminger/samsung-tv-usb-root](https://github.com/Luminger/samsung-tv-usb-root).

One-plug USB root for the Samsung 2017 Frame on the Kant-M platform running
Tizen 3.0, validated on:

```text
Device:   2017 Samsung Frame (Kant-M platform)
Firmware: T-KTMAKUC 1410.1 (TIZEN-3.0-TRUNK2017-KantM-RELEASE)
Tizen:    3.0.0, build T-KTMAKUC-REL-202602251505
Kernel:   Linux 4.1.10 ARMv7, base 0xc0008000
```

Boot the TV with the crafted USB stick inserted, then connect as root over SSH:

```text
$ ssh -i ~/.ssh/id_ed25519 root@192.168.1.40
uid=0(root) gid=0(root) groups=0(root),29(audio),6505(pulse-access),6506(pulse-rt)
Linux Samsung 4.1.10 #1 SMP PREEMPT Wed Jun 11 23:42:23 UTC 2025 armv7l GNU/Linux
```

The USB has two partitions:

1. an 8 MiB exFAT filesystem whose crafted `num_ext` entry triggers the shipped
   Samsung exFAT driver's stack overflow;
2. a 64 MiB FAT16 payload partition carrying a static `dropbearmulti`, the
   operator's `authorized_keys`, and the `stage1.sh` bootstrap.

The kernel chain is calibration-free: it uses an untouched runtime `ip`
pointer, copies a stage into an unreferenced fixed core-text cave, flushes the
cache, patches the UEP signature gate in RAM, invokes the signed `/bin/bash`
through `call_usermodehelper`, and parks the corrupted task with
`schedule_timeout_uninterruptible`. No UART, Developer Mode, pairing,
device-specific stack address, firmware rewrite or module padding is required.

## Build a stick

Requires [`uv`](https://docs.astral.sh/uv/), Python 3.11 or newer, Clang with
ARM integrated-assembler support, and `mtools` (`mformat`, `mcopy`, `mdir`) for
the FAT16 payload partition. Python dependencies (`pyelftools==0.33`,
`capstone==5.0.9`) are declared in `pyproject.toml` and locked in `uv.lock`.

The default build is the validated `dropbear` variant for the `kant-m` target:

```sh
uv sync
uv run python tools/build.py --authorized-keys ~/.ssh/id_ed25519.pub
```

`--target kant-m` and `--variant dropbear` are the defaults and may be omitted.
`--authorized-keys` defaults to `~/.ssh/id_ed25519.pub`. Output is
`out/kant-m-dropbear/usb.img`, together with its component files and
`manifest.json` recording sizes and SHA-256 hashes. An existing
`out/kant-m-dropbear` directory is removed and rebuilt. The build writes regular
files only; it does not connect to a TV or flash a disk.

Flash the image to the whole USB device:

```sh
sudo dd if=out/kant-m-dropbear/usb.img of=/dev/sdX bs=4M conv=fsync status=progress
sync
```

On macOS, `tools/write_usb.sh` performs the same write with an explicit
confirmation and refuses internal disks.

### Build with the published Docker image

GitHub Actions publishes multi-architecture images to GitHub Container Registry
(GHCR). Pull the latest image:

```sh
docker pull ghcr.io/bertrandom/samsung-tv-usb-root-kant-m:latest
```

Then mount your public key at `/keys/authorized_keys` and an output directory:

```sh
mkdir -p out
docker run --rm \
  -v "$HOME/.ssh/id_ed25519.pub:/keys/authorized_keys:ro" \
  -v "$PWD/out:/src/out" \
  ghcr.io/bertrandom/samsung-tv-usb-root-kant-m:latest
```

The key can also be supplied as key text through `AUTHORIZED_KEYS`, or
explicitly with `--authorized-keys`:

```sh
docker run --rm \
  -e AUTHORIZED_KEYS="$(cat ~/.ssh/id_ed25519.pub)" \
  -v "$PWD/out:/src/out" \
  ghcr.io/bertrandom/samsung-tv-usb-root-kant-m:latest

docker run --rm \
  -v "$PWD/id_ed25519.pub:/keys/my-key.pub:ro" \
  -v "$PWD/out:/src/out" \
  ghcr.io/bertrandom/samsung-tv-usb-root-kant-m:latest \
  --authorized-keys /keys/my-key.pub --dropbear-port 2222
```

The resulting image is written to `out/kant-m-dropbear/usb.img`.

To build the container image locally instead, run
`docker build -t samsung-tv-usb-root-kant-m .` and substitute that local tag
for `ghcr.io/bertrandom/samsung-tv-usb-root-kant-m:latest` in the commands
above.

Cold-boot the TV with the stick inserted (unplug from mains for ~3 minutes
first). Then:

```sh
ssh -i ~/.ssh/id_ed25519 root@TV_IP
```

The reference validated image in `out/kant-m-dropbear/usb.img` has SHA-256
`89b77d10c6b29775eb88ed74c819e961bbec409e66fb8fa7f3a33ed5c860aee4` for its
operator key. Rebuilds can differ in p2 metadata (mtools timestamps/serial) and
a different authorized key also changes the p2/USB hash; compare stage, cave
and p1 hashes when reproducing.

## What one plug does

1. p1 (8 MiB exFAT `TRIG`) is mounted/enumerated by storaged, hitting the
   `num_ext` overflow in `ffsReadDir` (`exfat_core.ko`).
2. The cave-copy chain runs:
   `ldm ip` (`0xc051adec`) → trampoline (`0xc0417e58`) → copy window
   (`0xc0100904`) → `memcpy` (`0xc023e740`) writes the blob to `0xc00083d8`,
   saves the advanced `r1`, flushes the cache, and jumps to the payload in the
   cave.
3. The payload patches the UEP gate (`0xc0211c70` → `mov r0,#2; bx lr`) and
   calls `call_usermodehelper("/bin/bash", ["-c", cmd], NULL, 0)` with the
   86-byte kernel command, then parks the corrupted task.
4. The kernel command mounts `/dev/sda2` at `/mnt` and sources `stage1.sh`.
5. `stage1.sh` detaches p1, copies dropbear into `/opt/bin`, installs
   `authorized_keys` and host keys under `/opt/etc/dropbear`, and starts
   key-only root `dropbear` on `0.0.0.0:22`.
6. Removing the stick and power-cycling clears the RAM UEP patch and the
   injected chain. Nothing is written to the TV firmware.

## Disk layout

| partition | format | contents |
|---|---|---|
| p1 | 8 MiB exFAT (type `0x07`, LBA 2048) | from-scratch crafted trigger |
| p2 | 64 MiB FAT16 (type `0x0e`, LBA 18432) | `dropbearmulti`, `authorized_keys`, `stage1.sh`, `parseinfo.sh` |

p2 is formatted FAT16 on purpose: the Linux vfat driver rejects FAT32 volumes
below the 65 525-cluster minimum. It is not auto-mounted by storaged; the
kernel command mounts `/dev/sda2` itself.

## Exact Kant-M target constants

All addresses come from the shipped T-KTMAKUC `kernel.bin`, cross-checked via
`__ksymtab`, never from a lab kernel:

| purpose | address |
|---|---:|
| cave backing range | `0xc0008358..0xc0009000` |
| cave copy destination | `0xc00083d8` |
| `ldm ip,{r2,r3,r4,r7,r8,sb,sl,sp,lr,pc}` | `0xc051adec` |
| trampoline (`mov r6,r4; blx r9`) | `0xc0417e58` |
| copy window (`r2=r5; r1=ip; r0=r6; blx r3`) | `0xc0100904` |
| copy-window exit (`sub sp,fp,#0x24`, 9-reg pop) | `0xc0100720` |
| save-`r1` gadget | `0xc00a27b8` |
| flush wrapper | `0xc001254c` |
| `v7_coherent_kern_range` | `0xc001bfbc` |
| `memcpy` | `0xc023e740` |
| UEP gate (`SfdUepVerifyFileSignature`) | `0xc0211c70` |
| `call_usermodehelper` | `0xc00389c4` |
| `schedule_timeout_uninterruptible` | `0xc0506f44` |
| injection offset | 1420 (`0x58c`) |

Kant-M's copy window takes its length from `r5`, which the `ldm ip` frame does
not load. The length is staged through the overflow-saved `r5` slot (stream
offset 524), and the two-instruction trampoline produces `r6 = r4` (destination)
before calling the copy window via `r9`. Because the copy-window exit is a
9-register pop, the cave layout shifts 4 bytes (`STORE_FRAME = CAVE+36`,
`FULL = CAVE+108`). The vulnerable `exfat_core.ko` is byte-identical across
the Kant family and the injection offset remains 1420.

See [research/findings/kant-m-chain.md](research/findings/kant-m-chain.md) and
[docs/USB-STICK.md](docs/USB-STICK.md).

## Key findings and caveats

* **Kernel command size is the critical budget.** The injected exFAT
  name-stream overflow must stay ≲ 1.85 KB. A ~2.07 KB command reboot-looped
  the TV with a kernel oops. Keep the command tiny (86 bytes proven) and put
  all logic on p2.
* **p2 is not auto-mounted.** A glob over `/opt/media/*` found nothing; the
  kernel command mounts `/dev/sda2` itself.
* **The stick is required on each cold boot.** The UEP patch is RAM-only and
  the injected chain vanishes on power-off. Root is re-established from the
  stick each boot.
* **Remove the stick once the shell is established.** Leaving it inserted
  across boots caused reboot loops on the validated unit.
* Persistent state under `/opt` (`/opt/bin/dropbearmulti`,
  `/opt/etc/dropbear/*`) survives; host keys are generated once and preserved.
* Only signed `/bin/bash` is invoked via `call_usermodehelper`; dropbear is
  unsigned and runs because the UEP gate is patched in RAM.
* **macOS read gotcha:** read the stick with `/dev/diskN` (buffered); raw
  `/dev/rdiskN` returned stale/empty data on the test host. The first 8 MiB
  hash is meaningless after macOS remounts p1 (`TRIG`) and rewrites its boot
  sector; use the MBR gap (offset 2048) / first 1 MiB instead.
* Use only on hardware you own. A wrong address can hang or reboot the TV.

## Which devices does this cover?

The exFAT `num_ext` overflow is present in the shipped Kant `exfat_core.ko`
and the module is byte-identical across the Kant family checked here. The
kernel addresses, trampoline and frame layout, however, are tied to the
T-KTMAKUC 1410.1 kernel image. A different Kant-M firmware release must be
checked against its own `kernel.bin`; if the kernel is identical the constants
apply, otherwise they must be re-derived. The port has been physically
validated only on the 2017 Samsung Frame with T-KTMAKUC 1410.1. See
[docs/FIRMWARE-COMPATIBILITY.md](docs/FIRMWARE-COMPATIBILITY.md).

## Repository layout

```text
tools/                 image, trigger, cave, stage and dropbear-volume builders
payload/               dropbear binary and p2 bootstrap scripts
research/findings/     Kant-M frame geometry, gadget addresses and static analysis
docs/                  compatibility, provenance and operator notes
tests/                 offline packaging and image checks
pyproject.toml         uv project dependencies
uv.lock                locked Python dependency resolution
Dockerfile             reproducible image builder (with docker-entrypoint.sh)
```

## Public prerequisites not included

This repository intentionally contains no Samsung firmware, decrypted images,
shipped proprietary modules, device certificates, keys or live device dump.
To rebuild addresses for another firmware, provide your legally obtained
`kernel.bin` and the matching modules as documented in
[docs/PROVENANCE.md](docs/PROVENANCE.md).

## Credits

The original USB-root research, the exFAT `num_ext` trigger builder, the
fixed-cave approach and the static dropbear payload come from
[Luminger/samsung-tv-usb-root](https://github.com/Luminger/samsung-tv-usb-root).
This repository adapts that work to the Kant-M platform; the port originated in
the [GiuseppeFiorillo/samsung-tv-usb-root-kant-m2](https://github.com/GiuseppeFiorillo/samsung-tv-usb-root-kant-m2)
fork.

## License

Code in this repository is AGPL-3.0-only, with the upstream license retained.
The upstream trigger builder is vendored unchanged. See
[docs/PROVENANCE.md](docs/PROVENANCE.md) for origins and credits.
