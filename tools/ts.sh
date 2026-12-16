#!/usr/bin/env bash
# Sync the workspace to gpu-host and run a command there in the venv, as the normal user.
#   tools/ts.sh '<command run inside the remote workspace copy>'
#   T3D_HOST  ssh target with root (e.g. root@gpu-host)   T3D_USER  the normal user there   T3D_MAIN  workspace path there
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; H=${T3D_HOST:?set T3D_HOST (ssh target of the GPU host)}
U=${T3D_USER:?set T3D_USER (the normal user on the GPU host)}; MAIN=${T3D_MAIN:?set T3D_MAIN (workspace path on the GPU host)}
# T3D_REMOTE_DIR: a separate gpu-host copy per git worktree (parallel work); its runs/ links to the main runs.
D=${T3D_REMOTE_DIR:-$MAIN}
tar -C "$ROOT" --exclude=.git --exclude=runs --exclude=__pycache__ --exclude=node_modules -cf - . | ssh -o BatchMode=yes $H "mkdir -p $D && tar -C $D --no-same-owner -xf - && { [ -e $D/runs ] || ln -s $MAIN/runs $D/runs; } && chown -R $U: $D"
printf 'cd %s && export PATH=$HOME/opt/teardown3d/.venv/bin:$PATH XDG_RUNTIME_DIR=/run/user/$(id -u) && %s\n' "$D" "$1" | ssh -o BatchMode=yes $H "runuser -l $U -c 'bash -s'"
