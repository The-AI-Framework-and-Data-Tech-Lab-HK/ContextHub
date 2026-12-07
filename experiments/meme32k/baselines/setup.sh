#!/usr/bin/env bash
# Run from any directory. All downloaded source and venvs live under outputs/.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
repo="$root/outputs/meme32k-upstream"
wiki="$repo/code/.deps/claude-memory-compiler"
envs="$root/outputs/meme32k-envs"
py=${PYTHON:-python3.13}

"$py" -c 'import sys; assert (3, 12) <= sys.version_info[:2] <= (3, 13), "Use Python 3.12 or 3.13"'
checkout() {
    local url=$1 dest=$2 commit=$3 patch=$4
    mkdir -p "$(dirname "$dest")"
    if [[ ! -d "$dest/.git" ]]; then
        git clone "$url" "$dest"
        git -C "$dest" checkout --detach "$commit"
    fi
    [[ "$(git -C "$dest" rev-parse HEAD)" == "$commit" ]] || {
        echo "Expected $commit in $dest. Choose a fresh install directory." >&2
        return 1
    }
    if ! git -C "$dest" apply --reverse --check "$patch" 2>/dev/null; then
        git -C "$dest" apply "$patch"
    fi
}
checkout https://github.com/SeokwonJung-Jay/MEME-public.git "$repo" \
    0271ad85389a963cbc4892a36391f868ba4d18d1 "$here/meme.patch"
if ! git -C "$repo" apply --reverse --check "$here/accounting.patch" 2>/dev/null; then
    git -C "$repo" apply "$here/accounting.patch"
fi
checkout https://github.com/coleam00/claude-memory-compiler.git "$wiki" \
    54eddd709e83d3be244e9c56c9fc3a6cf375d534 "$here/wiki.patch"

install_env() {
    local dest="$envs/$1"
    shift
    [[ -x "$dest/bin/python" ]] || "$py" -m venv "$dest"
    "$dest/bin/python" -m pip install openai==2.44.0 "$@"
    "$dest/bin/python" -m pip check
}
install_env files
install_env mem0 mem0ai==2.0.2 qdrant-client==1.17.1 tiktoken==0.12.0
install_env graphiti graphiti-core==0.28.2
