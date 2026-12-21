#!/usr/bin/env bash
set -euo pipefail

# Pixi resolves the four editable Eozilla packages relative to this repository.
branch="${EOZILLA_BRANCH:-main}"
branch_ref="refs/heads/$branch"
if ! git check-ref-format "$branch_ref"; then
    printf 'Invalid Eozilla branch name: %s\n' "$branch" >&2
    exit 1
fi

mkdir ../eozilla
git init --quiet ../eozilla
git -C ../eozilla fetch --depth=1 https://github.com/eo-tools/eozilla.git "$branch_ref"
git -C ../eozilla checkout --detach FETCH_HEAD
