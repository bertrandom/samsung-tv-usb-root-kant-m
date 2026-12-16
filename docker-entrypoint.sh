#!/bin/sh
# Build a USB image inside the container. Extra arguments are passed to
# tools/build.py. The authorized key can be supplied by:
#   * --authorized-keys /path/to/key.pub
#   * mounting a key at /keys/authorized_keys
#   * mounting a Docker secret at /run/secrets/authorized_keys
#   * setting AUTHORIZED_KEYS to the key text
set -eu

keys=""
for candidate in /keys/authorized_keys /run/secrets/authorized_keys; do
    if [ -f "$candidate" ]; then
        keys="$candidate"
        break
    fi
done

if [ -z "$keys" ] && [ -n "${AUTHORIZED_KEYS:-}" ]; then
    keys=/tmp/authorized_keys
    printf '%s\n' "$AUTHORIZED_KEYS" > "$keys"
    chmod 600 "$keys"
fi

has_keys=false
for arg in "$@"; do
    case "$arg" in
        --authorized-keys|--authorized-keys=*) has_keys=true ;;
    esac
done

if [ "$has_keys" = false ] && [ -n "$keys" ]; then
    set -- --authorized-keys "$keys" "$@"
fi

exec uv run --no-sync python /src/tools/build.py "$@"
