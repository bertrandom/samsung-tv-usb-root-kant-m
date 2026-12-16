#!/bin/bash
# Optional persistence anchor.  Stock firmware's AT-HUB.service runs
# `/opt/etc/parseinfo.sh &` at boot as root and the file ships absent, so this
# is the only definition.  It can only start dropbear once the UEP gate is down
# (i.e. in the same boot as the kernel LPE), because dropbearmulti exec is
# UEP-dispatched; there is no runtime permissive switch.
DB=/opt/bin/dropbearmulti
D=/opt/etc/dropbear
PORT="${DROPBEAR_PORT:-22}"
[ -x "$DB" ] || exit 0
chmod 600 "$D/authorized_keys" 2>/dev/null
if "$DB" dropbear -V >/dev/null 2>&1; then
    pgrep -f "dropbearmulti dropbear" >/dev/null 2>&1 \
        || "$DB" dropbear -r "$D/dropbear_host_ed25519" \
                          -r "$D/dropbear_host_rsa" \
                          -p "0.0.0.0:$PORT" -s -g
fi
