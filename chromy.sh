#!/bin/bash
# Chromy build steps, called by the workflows from the repository root.
#   ./chromy.sh runner                         free disk and add swap on a GitHub runner
#   ./chromy.sh prepare                        fetch Chromium, apply every patch
#   ./chromy.sh gen <cpu>                      write args.gn, run gn, settle timestamps
#   ./chromy.sh compile <cpu> <min> <target..> build for at most <min> minutes (exit 124: time is up)
#   ./chromy.sh pack <cpu> | unpack <cpu>      save or restore the build state in ./state
#   ./chromy.sh apk <cpu>                      copy the built APK, still unsigned, into ./release
set -eo pipefail

EPOCH=1577836800 # one fixed date for all sources, so ninja sees the same tree on every runner
SRC=$PWD/chromium/src
STATE=$PWD/state

die() { echo "::error::$*"; exit 1; }

load() {
    # common.sh reads the Chromium version from Vanadium's tag, which a shallow submodule lacks
    if ! git -C vanadium describe --tags --exact-match >/dev/null 2>&1; then
        local sha tag
        sha=$(git -C vanadium rev-parse HEAD)
        tag=$(git -C vanadium ls-remote --tags origin | awk -v s="$sha" '$1 == s { sub("refs/tags/", "", $2); sub(/\^\{\}$/, "", $2); if (!t) t = $2 } END { print t }')
        [ -n "$tag" ] || die "no Vanadium tag for $sha"
        git -C vanadium fetch --depth 1 origin "refs/tags/$tag:refs/tags/$tag"
    fi
    source common.sh
    [ -n "$VERSION" ] || die "Chromium version not found"
    export PATH="$SCRIPT_DIR/depot_tools:$PATH"
}

release() { echo "Chromium $VERSION, Vanadium $(git -C vanadium rev-parse HEAD)"; }

runner() {
    sudo rm -rf /usr/local/lib/android /usr/share/dotnet /opt/ghc /usr/local/.ghcup /usr/share/swift /opt/hostedtoolcache/CodeQL
    sudo fallocate -l 16G /chromy.swap
    sudo chmod 600 /chromy.swap
    sudo mkswap /chromy.swap >/dev/null
    sudo swapon /chromy.swap
    df -h / | tail -1
    free -h
}

prepare() {
    load
    git config --global user.name chromy-ci
    git config --global user.email ci@chromy.invalid
    install_deps zstd

    # upstream's functions and patch.sh are not written for "set -e": check their results instead
    set +e
    fetch_chromium
    [ "$PWD" = "$SRC" ] || die "Chromium checkout failed"
    [ ! -d .git/rebase-apply ] || die "a Vanadium patch does not apply to $VERSION"
    [ "$(git rev-list --count HEAD)" -gt 1 ] || die "Vanadium patches were not applied"
    local try
    for try in 1 2 3; do
        sync_chromium && break
        [ $try -lt 3 ] || die "gclient sync failed"
        sleep $((try * 90))
    done
    ./build/install-build-deps.sh --no-prompt || die "build dependencies failed"
    unset PATCHED
    source "$SCRIPT_DIR/patch.sh"
    [ -n "$PATCHED" ] || die "patch.sh did not finish"
    set -e

    local patch
    for patch in "$SCRIPT_DIR"/chromy/patches/*.patch; do
        [ -e "$patch" ] || continue
        git apply --whitespace=nowarn "$patch" || die "$(basename "$patch") does not apply"
    done
    python3 "$SCRIPT_DIR/chromy/patch.py" "$SRC"
    python3 "$SCRIPT_DIR/chromy/retranslate.py" "$SRC" "chromium_$VERSION"
}

# hash of every source file that differs from the upstream release; patched submodules (v8...)
# only change together with Vanadium, and a state is never reused across Vanadium versions
changes() (
    cd "$SRC"
    { git diff --name-only --diff-filter=d --ignore-submodules=all "chromium_$VERSION"; git ls-files -o --exclude-standard; } |
        grep -v '/$' | sort -u | tr '\n' '\0' | xargs -0 -r sha1sum | sort
)

gen() {
    local cpu=$1 out=$SRC/out/$1
    load
    mkdir -p "$out"
    {
        grep -vE '^(target_cpu|symbol_level|use_siso|generate_linker_map) *=' args.gn
        cat <<GN
target_cpu = "$cpu"
symbol_level = 0
blink_symbol_level = 0
v8_symbol_level = 0
use_siso = false
generate_linker_map = false
android_static_analysis = "off"
treat_warnings_as_errors = false
GN
    } > "$out/args.gn"
    (cd "$SRC" && gn gen "out/$cpu")
    changes > changes.now # before the timestamps change, while git's index is still valid
    echo "$(wc -l < changes.now) source files differ from Chromium $VERSION"
    find "$SRC" \( -path "$SRC/out" -o -name .git \) -prune -o -print0 |
        xargs -0 -P 4 -n 2000 touch -h -d "@$EPOCH"

    # state saved by another commit: rebuild whatever depends on the files that changed since
    if [ -e "$STATE/changes" ] && [ "$(cat "$STATE/commit")" != "$(git rev-parse HEAD)" ]; then
        { diff "$STATE/changes" changes.now || true; } | sed -nE 's/^[<>] [0-9a-f]{40} [ *]//p' | sort -u |
            while read -r file; do
                if [ -e "$SRC/$file" ]; then touch "$SRC/$file"; echo "changed: $file"; fi
            done
    fi
}

compile() {
    local cpu=$1 minutes=$2 rc=0
    shift 2
    export AUTONINJA_BUILD_ID="chromy-$cpu"
    timeout --signal=INT --kill-after=180 "${minutes}m" \
        "$SRC/third_party/ninja/ninja" -C "$SRC/out/$cpu" -j "${JOBS:-5}" "$@" || rc=$?
    return $rc
}

pack() {
    load
    rm -rf "$STATE"
    mkdir -p "$STATE"
    cp changes.now "$STATE/changes"
    git rev-parse HEAD > "$STATE/commit"
    release > "$STATE/version"
    tar -C "$SRC/out" -cf - "$1" | zstd -T0 -3 -q | split -b 3900m - "$STATE/part-"
    du -sh "$STATE"
}

unpack() {
    load
    [ "$(cat "$STATE/version")" = "$(release)" ] || die "the saved state is for $(cat "$STATE/version"), not $(release)"
    mkdir -p "$SRC/out"
    cat "$STATE"/part-* | zstd -d -q | tar -C "$SRC/out" -xf -
    rm -f "$STATE"/part-*
}

# The build signs with Chromium's public test key. The real key is used by the workflow's
# sign job, on a clean runner that has not run any of the code fetched here.
apk() {
    local cpu=$1 name
    load
    name=chromy-$(cat chromy/VERSION)-chromium-$VERSION-$cpu-unsigned.apk
    rm -rf release
    mkdir -p release
    cp "$SRC/out/$cpu/apks/ChromePublic.apk" "release/$name"
    git rev-parse HEAD > release/commit
    (cd release && sha256sum "$name" | tee SHA256)
}

"$@"
