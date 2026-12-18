#!/bin/sh
# Links the coordinator, coordinator-setup, fleet-sweep and meta-coordinator
# skills into pi's skills folder and the coordinator-watch extension into its
# extensions folder, then checks what they need.
#
#   ./install.sh            link the skills and the extension
#   ./install.sh --remove   remove the links this script made
#
# PI_SKILLS_DIR and PI_EXTENSIONS_DIR choose other folders. Both default to
# folders in pi's agent dir, $PI_CODING_AGENT_DIR or ~/.pi/agent. Run /reload in
# a running pi session, or start a new one, to load them.

set -eu

REPO=$(CDPATH='' cd "$(dirname "$0")" && pwd -P)
PI_AGENT_DIR=${PI_CODING_AGENT_DIR:-${HOME:-}/.pi/agent}
SKILLS_DIR=${PI_SKILLS_DIR:-$PI_AGENT_DIR/skills}
EXTENSIONS_DIR=${PI_EXTENSIONS_DIR:-$PI_AGENT_DIR/extensions}
SKILLS="coordinator coordinator-setup fleet-sweep meta-coordinator"
EXTENSION=coordinator-watch.ts

say() { printf '%s\n' "$*"; }

links() {
    for skill in $SKILLS; do
        printf '%s %s\n' "$SKILLS_DIR/$skill" "$REPO/skills/$skill"
    done
    printf '%s %s\n' "$EXTENSIONS_DIR/$EXTENSION" "$REPO/pi/extensions/$EXTENSION"
}

if [ "${1:-}" = "--remove" ]; then
    links | while read -r link target; do
        if [ -L "$link" ] && [ "$(readlink "$link")" = "$target" ]; then
            rm "$link"
            say "removed $link"
        fi
    done
    exit 0
fi

mkdir -p "$SKILLS_DIR" "$EXTENSIONS_DIR"
failed=$(links | while read -r link target; do
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$target" ]; then
        say "already linked: $link" >&2
    elif [ -e "$link" ] || [ -L "$link" ]; then
        say "not linked: $link already exists. Move it aside, then run this again." >&2
        printf 1
    else
        ln -s "$target" "$link"
        say "linked $link" >&2
    fi
done)

for skill in $SKILLS; do
    if [ -n "${HOME:-}" ] && [ -e "$HOME/.agents/skills/$skill" ]; then
        say "note: ~/.agents/skills/$skill exists too, and pi also reads that folder. Remove it so pi loads one copy."
    fi
done

say ""
missing=0
for tool in pi git python3; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        say "missing required: $tool (see README.md, Requirements)"
        missing=1
    fi
done
if command -v python3 >/dev/null 2>&1 && ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    say "python3 is older than 3.9"
    missing=1
fi
[ "$missing" = 0 ] && say "Every required tool was found."

for tool in hc herdr-app; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        say "not found (required to start delegates; notes, status, fleet-sweep and config tools work without it): $tool"
    fi
done
command -v gh >/dev/null 2>&1 || say "optional (for GitHub pull requests and issues): gh not found"

config=${COORDINATOR_CONFIG:-$HOME/.config/coordinator/config.json}
[ -f "$config" ] || say "No config at $config, so every setting takes its default. Run /skill:coordinator-setup or see config.example.json."

[ -z "$failed" ] && exit 0 || exit 1
