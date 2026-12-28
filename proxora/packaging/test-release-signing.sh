#!/usr/bin/env bash
# Tests for sign-release.sh, verify-release.sh and write-quantum-ready.sh.
# Needs OpenSSL 3.5 or later. Uses throwaway keys in a temporary folder.
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; cd "$T" || exit 1
fail=0
check() { if [[ $2 == "$3" ]]; then echo "ok    $1"; else echo "FAIL  $1"; fail=1; fi; }
key() { openssl genpkey -algorithm "$1" -out "$2.pem" 2>/dev/null && openssl pkey -in "$2.pem" -pubout -out "$2.pub"; }
key ML-DSA-65 pq || { echo "needs OpenSSL 3.5 or later" >&2; exit 1; }
key ML-DSA-65 other; key RSA rsa
report() { "$HERE/write-quantum-ready.sh" "$1" "$2" "$T/Q.md" >/dev/null 2>&1; echo $?; }
have() { [[ -f $T/Q.md ]] && echo yes || echo no; }

echo one > a.bin; "$HERE/sign-release.sh" a.bin pq.pem >/dev/null
check "a good release passes"            "$(report a.bin pq.pub)" 0
check "and the file is written"          "$(have)" yes
check "another key is refused"           "$(report a.bin other.pub)" 1
check "and the old file is removed"      "$(have)" no
report a.bin pq.pub >/dev/null; echo two >> a.bin
check "a changed release is refused"     "$(report a.bin pq.pub)" 1
check "and no file stays behind"         "$(have)" no
echo old > b.bin; "$HERE/sign-release.sh" b.bin rsa.pem >/dev/null
check "a classical RSA key is refused"   "$(report b.bin rsa.pub)" 1
check "and no file is written"           "$(have)" no
exit $fail
