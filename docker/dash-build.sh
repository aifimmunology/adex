#!/bin/bash

#!/usr/bin/env bash
set -euo pipefail

echo "Starting apt-get"

apt-get update

apt-get install -y --no-install-recommends \
    curl \
    ca-certificates

echo "Installing Pixi"

curl -fsSL https://pixi.sh/install.sh | bash

# Add pixi to PATH for current shell
export PATH="$HOME/.pixi/bin:$PATH"

echo "Pixi version:"
pixi --version

echo "Installing environment from pixi.toml"

# Assumes pixi.toml exists in current working directory
pixi install --manifest-path /home/workspace/pixi.toml

echo "Environment successfully created"