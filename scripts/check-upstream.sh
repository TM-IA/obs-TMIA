#!/bin/bash
# Compare the versions in inventory.csv with the versions available upstream.
# Usage: check-upstream.sh [--issues]
#   --issues  open GitHub issues: new versions, oo7-daemon reaching the version of
#             oo7-pam, scheduled check about to be turned off (needs gh, GH_REPO)
# Exit status: 0 all sources read, 1 on any failure.
set -euo pipefail

cd "$(dirname "$0")/.."
workflow=check-upstream.yml
issues=false
case "${1:-}" in
    --issues) issues=true ;;
    "") ;;
    *) sed -n '3,5s/^# //p' "$0" >&2; exit 1 ;;
esac

fetch() {
    curl -fsSL --retry 3 --max-time 60 "$@"
}

# Highest plain version on stdin, without the leading "v"; fails if none
highest() {
    sed -nE 's/^v?([0-9]+(\.[0-9]+)*)$/\1/p' | sort -V | tail -n 1 | grep .
}

github_release() { # owner/repo
    local auth=()
    # Unauthenticated requests share a low rate limit on the runners
    [ -z "${GH_TOKEN:-}" ] || auth=(-H "Authorization: Bearer $GH_TOKEN")
    fetch "${auth[@]}" "https://api.github.com/repos/$1/releases/latest" | jq -r .tag_name | highest
}

gitlab_tag() { # owner/repo
    fetch "https://gitlab.com/api/v4/projects/${1//\//%2F}/repository/tags?per_page=100" |
        jq -r '.[].name' | highest
}

tumbleweed_package() { # package
    fetch https://download.opensuse.org/tumbleweed/repo/oss/x86_64/ |
        sed -nE "s/.*[\"\/>]$1-([0-9][^-\"<>]*)-[^-\"<>]*\.x86_64\.rpm.*/\1/p" | highest
}

open_issue() { # title body
    local titles
    # Closed issues count too: a version is reported once
    titles=$(gh api --paginate "repos/$GH_REPO/issues?state=all&per_page=100" --jq '.[].title') || return 1
    if grep -qxF -- "$1" <<< "$titles"; then
        echo "  already reported"
        return 0
    fi
    # The assignee is notified even without watching the repository
    gh issue create --repo "$GH_REPO" --title "$1" --body "$2" --assignee "${GH_REPO%%/*}"
}

# GitHub disables scheduled workflows after 60 days without repository activity
warn_inactivity() {
    local pushed stop
    pushed=$(gh api "repos/$GH_REPO" --jq .pushed_at) && pushed=$(date -d "$pushed" +%s) || return 1
    [ $(($(date +%s) - pushed)) -ge $((50 * 86400)) ] || return 0
    stop=$(date -u -d "@$((pushed + 60 * 86400))" +%F)
    echo "no push for 50 days or more, the scheduled check stops on $stop"
    open_issue "Scheduled check stops on $stop" \
        "GitHub disables scheduled workflows after 60 days without repository activity. Push a commit before $stop, or turn the check on again afterwards: \`gh workflow enable $workflow\`."
}

status=0
while IFS=, read -r package _ _ upstream _ current _; do
    case "$package,$upstream" in
        oo7-pam,*) # must match the daemon shipped by openSUSE
            source=oo7-daemon
            found=$(tumbleweed_package "$source") || found="" ;;
        *,https://github.com/*)
            source=$package
            found=$(github_release "${upstream#https://github.com/}") || found="" ;;
        *,https://gitlab.com/*)
            source=$package
            found=$(gitlab_tag "${upstream#https://gitlab.com/}") || found="" ;;
        *)
            source=$package
            found="" ;;
    esac
    if [ -z "$found" ]; then
        echo "$package: FAIL, no version found for $source ($upstream)" >&2
        status=1
        continue
    fi

    title="$source $found released"
    [ "$source" = "$package" ] || title="$source $found is in Tumbleweed"
    if [ "$found" = "$current" ]; then
        echo "$package $current: up to date"
        [ "$source" != "$package" ] || continue
        body="\`$package\` $current can now be installed: it needs \`$source\` in the same version."
    elif [ "$(printf '%s\n' "$current" "$found" | highest)" = "$found" ]; then
        echo "$package $current: $source $found available"
        body="\`$package\` is at $current. Update procedure: \`packages/$package/NOTE.md\`."
    else
        echo "$package $current: $source is still at $found"
        continue
    fi
    if $issues; then
        open_issue "$title" "$body" || status=1
    fi
done < <(tail -n +2 inventory.csv)

if $issues; then
    warn_inactivity || status=1
elif command -v gh > /dev/null; then
    state=$(gh api "repos/{owner}/{repo}/actions/workflows/$workflow" --jq .state 2> /dev/null) || state=unknown
    echo "scheduled check on GitHub: $state"
    [ "$state" != disabled_inactivity ] || echo "  turn it on again: gh workflow enable $workflow"
fi
exit "$status"
