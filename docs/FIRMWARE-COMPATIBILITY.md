# Firmware and model compatibility

## Validated target

| Target | Evidence |
|---|---|
| 2017 Samsung Frame / Kant-M / T-KTMAKUC 1410.1 | Root SSH shell observed on one device |
| Other Kant-M models on the same kernel image | Same exFAT driver path; kernel constants must match byte-for-byte |
| Other Kant-M firmware releases | Kernel addresses, trampoline and frame layout must be re-derived unless the kernel is identical |
| Kant-M2 / upstream Muse-M / T-MSMDEUC targets | Outside this port; use the upstream project or a separate port |

The original research and this port target the 2017 Samsung Frame on the
Kant-M platform, firmware `T-KTMAKUC` 1410.1
(`TIZEN-3.0-TRUNK2017-KantM-RELEASE`, Tizen 3.0.0 build
`T-KTMAKUC-REL-202602251505`).

The exFAT `num_ext` overflow lives in the shipped `exfat_core.ko` and is present
in the Kant-M driver. The vulnerable module is byte-identical across the Kant
family checked here, and the injection offset (1420) and ffsReadDir frame
geometry carry across. The kernel chain is different from Kant-M2: the cave
address and gadgets, the trampoline needed because Kant-M's copy window reads
its length from `r5`, the UEP gate and the usermode-helper symbol are read from
a specific `kernel.bin`. A different firmware release can change any of them.
Matching a version string does not establish that another device's kernel is
identical. Re-derive the constants from the target image before building for
another release.

## Firmware artifacts used for this port

| Artifact | SHA-256 |
|---|---|
| T-KTMAKUC.zip | `f09733b139fd4be18468ad211ba5e867496d626932a2e271027abb4bf59b2d34` |
| upgrade.msd | `1883734c4892a5a4da090992cbd6c41ff95a5d2405c98c6ab93b3103416069cf` |
| out-kantm/uImage | `0d950f3d70b51aa43303998a8a8f6cbf21dddf8f041edd4e7d5560699a00ae2a` |
| out-kantm/platform.img | `ab278426542896558bd1a35782f79055510dd9cd21e42ced0c1b24dd622ce6b8` |
| kantm-analysis/kernel.bin (base `0xc0008000`) | `98f9a77ed88f565395d18c84ada116ae4527cd65c29aef7afd265f47615dbb8a` |
| exfat_core.ko | `bca8156fcc0134f3ca471f0738abd5cac642a177be47cf307f8c2b6e2509d11c` |
| exfat_fs.ko | `573766ec18b3465258b1c7fc21bbf68d64e956edbad3d944742565f2038f24d2` |

Firmware extraction used `unzip` → `upgrade.msd` (MSDU11), `bugficks/msddecrypt`
with key `T-KTM = d0d49d5f36f5c0da50062fbf32168f5b`, and `gtors/vdfs-unpack` for
the VDFS4 `platform.img` rootfs. Firmware and extracted vendor files are not
redistributed.

## Operational limits

The USB stick is required at every cold boot and root does not survive a
restart: the UEP patch is RAM-only, the injected chain is volatile, and nothing
is written to the TV firmware. Persistent state under `/opt` (dropbear binary
and host keys) is preserved, but SSH is not re-established without the stick.
Leaving the stick inserted across several boots caused a reboot loop on the
validated unit; remove it once the shell is established.

Static compatibility is not permission to use an image on another set. A wrong
address can hang or reboot the TV.
