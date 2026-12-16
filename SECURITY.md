# Security / responsible use

This repository contains a working kernel exploit for a Samsung TV firmware
target. Use it only on hardware you own or are explicitly authorized to test.

The port was hardware-tested only on a 2017 Samsung Frame with Kant-M firmware
T-KTMAKUC 1410.1. The exFAT bug is present across the Kant family, but the
kernel addresses, trampoline and frame layout are specific to the kernel image.
A mismatch can hang or reboot the TV. Static compatibility is not permission to
use an image on another set.

Before testing:

* keep the official firmware recovery image available;
* verify the generated image checksum and the destination block device;
* keep the USB stick required for every cold boot: root established by the
  injected chain does not survive a restart;
* remove the stick once the shell is established (leaving it inserted across
  boots caused reboot loops on the validated unit);
* understand that a failed p1 trigger can require a power cycle.

Root is served by dropbear over SSH (key-only, root) started by the p2
bootstrap after the UEP gate is patched in RAM. The port defaults to 22 and
listens on all interfaces; keep it on a trusted LAN or firewall it. The
unsigned dropbear binary runs only because the UEP gate is patched in RAM for
the current boot.

Do not submit device-private certificates, keys, serial numbers, live
inventory, or proprietary firmware/modules to this repository. Never commit a
device dump or captured session log.

For security-sensitive contact, open a minimal GitHub issue requesting a
private channel; do not attach secrets or affected third-party data.
