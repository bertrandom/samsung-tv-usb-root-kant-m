# Provenance — Samsung Tizen TV (2017 Frame, Kant-M)

## Device

| | |
|---|---|
| Device | 2017 Samsung Frame, Kant-M platform |
| Firmware | `T-KTMAKUC` 1410.1 (`TIZEN-3.0-TRUNK2017-KantM-RELEASE`) |
| Tizen | 3.0.0, build `T-KTMAKUC-REL-202602251505` |
| Kernel | Linux 4.1.10 ARMv7, load base `0xc0008000` |

## Firmware acquisition and extraction

Firmware package used for the port: `T-KTMAKUC.zip`.

| Artifact | SHA-256 |
|---|---|
| `T-KTMAKUC.zip` | `f09733b139fd4be18468ad211ba5e867496d626932a2e271027abb4bf59b2d34` |
| `upgrade.msd` | `1883734c4892a5a4da090992cbd6c41ff95a5d2405c98c6ab93b3103416069cf` |
| `out-kantm/uImage` | `0d950f3d70b51aa43303998a8a8f6cbf21dddf8f041edd4e7d5560699a00ae2a` |
| `out-kantm/platform.img` | `ab278426542896558bd1a35782f79055510dd9cd21e42ced0c1b24dd622ce6b8` |
| `kantm-analysis/kernel.bin` (base `0xc0008000`) | `98f9a77ed88f565395d18c84ada116ae4527cd65c29aef7afd265f47615dbb8a` |

`info.txt` inside the archive reports `model string: T-KTMAKUC`, version 1410.1,
build 20260225, image
`TIZEN-3.0-TRUNK2017-KantM-RELEASE_20260225.1`, release
`SWU-OU_T-KTMAKUC-01410-260225-Release`.

Extraction steps used outside this repository:

1. `unzip` extracts `T-KTMAKUC/image/upgrade.msd` (MSDU11).
2. `bugficks/msddecrypt` decrypts the container with key
   `T-KTM = d0d49d5f36f5c0da50062fbf32168f5b`.
3. `gtors/vdfs-unpack` extracts the VDFS4 `platform.img` rootfs.
4. The Linux kernel is taken from the decrypted `uImage` and `.text` is
   extracted as `kernel.bin` at base `0xc0008000`.

The exFAT modules are extracted from the same firmware:

| Module | SHA-256 |
|---|---|
| `exfat_core.ko` | `bca8156fcc0134f3ca471f0738abd5cac642a177be47cf307f8c2b6e2509d11c` |
| `exfat_fs.ko` | `573766ec18b3465258b1c7fc21bbf68d64e956edbad3d944742565f2038f24d2` |

`exfat_core.ko` is byte-identical across the Kant family. Address
re-derivation uses `kernel.bin`; firmware, modules, decrypted images and device
dumps must be obtained separately and kept out of Git.

## Upstream

Project: <https://github.com/Luminger/samsung-tv-usb-root>

Reference commit: `223f1cd6cca185f93fe7db53ef71eb52963a7086`.

`tools/mk_trigger.py` is copied byte-for-byte from that commit. Its SHA-256 is
`b2dfdd3edf94098c6b5c8c1245ffd186de2a41dfdbd567e523c2ff2b9078b355`.
The upstream LICENSE is retained without modification.

The Kant-M work adapts the upstream exFAT entry overflow, fixed-cave chain and
static dropbear payload. Frame geometry and gadget addresses were checked
against the Kant-M firmware artifacts listed above. Upstream's hardware
validation does not automatically extend to this target.

## Local changes

* Kant-M kernel constants, trampoline (`0xc0417e58`), copy-window chain,
  9-register frame layout and UEP gate at `0xc0211c70`.
* Fixed-cave kernel stages for proof, UEP, dropbear, marker and diagnostic
  profiles.
* Trigger builder and independent first-principles exFAT verifier for the
  Kant-M frame words (`r5@524`, `fp@548`, `sp@552`, `pc@556`).
* FAT16 dropbear payload volume builder (`mtools`) and `stage1.sh` bootstrap.
* Deterministic FAT32 proof-volume generator for the non-dropbear variants.
* Offline packaging and image tests.

## License

This is derivative work distributed under AGPL-3.0-only. Luminger's
attribution and license must be preserved. Dropbear/musl/GPL notices live under
`payload/`. Special thanks to Luminger and the researchers credited by the
upstream project.
