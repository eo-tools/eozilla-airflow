#!/usr/bin/env bash
set -euo pipefail

# Pixi resolves the four editable Eozilla packages relative to this repository.
revision=55b9d37334c2bb02cfee2daa69fb26b203da6704
mkdir ../eozilla
git init --quiet ../eozilla
git -C ../eozilla fetch --depth=1 https://github.com/eo-tools/eozilla.git "$revision"
git -C ../eozilla checkout --detach FETCH_HEAD
