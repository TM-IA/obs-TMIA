#!/bin/bash
# Check that the targeted SELinux policy lets the installed helper read
# Snapper metadata. Works on the policy files, SELinux need not be enabled.
# Usage: check-selinux-policy.sh <systemd unit>
set -euo pipefail

unit=$1
root=/etc/selinux/targeted
policy=$(find "$root/policy" -name 'policy.*' | sort -V | tail -n 1)
helper=$(sed -n 's/^ExecStart=\([^ ]*\).*/\1/p' "$unit")
if [ -z "$policy" ] || [ -z "$helper" ]; then
    echo "FAIL: no policy in $root or no ExecStart in $unit" >&2
    exit 1
fi

file_type=$(/usr/sbin/matchpathcon -n -f "$root/contexts/files/file_contexts" "$helper" | cut -d: -f3)

# Without a transition rule the service stays in the domain of systemd
domain=$(sesearch -T -s init_t -t "$file_type" -c process "$policy" |
    sed -n 's/^type_transition init_t [^ ]*:process \([^; ]*\);.*/\1/p')
domain=${domain:-init_t}

echo "$helper: type $file_type, domain $domain"
if [ -z "$(sesearch -A -s "$domain" -t snapperd_data_t -c file -p read "$policy")" ]; then
    echo "FAIL: $domain cannot read snapperd_data_t files" >&2
    exit 1
fi
