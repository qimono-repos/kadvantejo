#!/usr/bin/env bash
# Write QUANTUM-READY.md, but only for a release that passes verify-release.sh.
#
#   packaging/write-quantum-ready.sh <artifact> <public-key.pem> [output]
#
# On a failed check it writes nothing, removes an older file at that path, and
# exits with an error: a stale "yes" is worse than no file.
set -euo pipefail

ARTIFACT=${1:?usage: write-quantum-ready.sh <artifact> <public-key.pem> [output]}
PUBKEY=${2:?usage: write-quantum-ready.sh <artifact> <public-key.pem> [output]}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
OUT=${3:-$HERE/../QUANTUM-READY.md}

if ! "$HERE/verify-release.sh" "$ARTIFACT" "$PUBKEY"; then
  rm -f "$OUT"
  echo "NOT WRITTEN: $(basename "$ARTIFACT") did not pass, so there is no QUANTUM-READY.md" >&2
  exit 1
fi

NAME=$(basename "$ARTIFACT")
DIGEST=$(sha256sum "$ARTIFACT" | cut -d' ' -f1)
KEYPRINT=$(openssl pkey -pubin -in "$PUBKEY" -outform DER | sha256sum | cut -d' ' -f1)
ALGORITHM=$(openssl pkey -pubin -in "$PUBKEY" -noout -text | sed -n '1s/ Public-Key:.*//p')

cat > "$OUT" <<EOF
# Quantum-ready: signature checked

**Qimono (TM) checks.** This file was written by a program, not by a person. It
exists only because the release below passed its $ALGORITHM signature check.

| | |
|---|---|
| Release | \`$NAME\` |
| Signature | $ALGORITHM (FIPS 204) |
| SHA-256 of the release | \`$DIGEST\` |
| SHA-256 of the public key | \`$KEYPRINT\` |
| Checked | $(date -u +%Y-%m-%d) (UTC) |

## What this means

The release was signed by whoever holds this key, and not one byte has changed
since. ML-DSA is designed so that a quantum computer cannot forge the signature.

## What it does not mean

- It is not a security audit of the program.
- It says nothing about how the program protects your data when it runs.
- It does not prove whose key this is. Compare the key's SHA-256 with one you got
  somewhere else.

## Do not trust this file, check it

\`\`\`bash
packaging/verify-release.sh $NAME release-public.pem
\`\`\`

If the check fails, the release is not the one described here, whatever this
file says.
EOF
echo "WROTE: $OUT"
