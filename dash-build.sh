#!/bin/bash
echo "Starting apt-get"
apt-get update
apt-get install -y --no-install-recommends r-base
apt-get install -y pkg-config python3-venv libhdf5-serial-dev
cd /opt/dash
ls -l
touch requirements_linux.txt
cat requirements_linux.txt | xargs -n 1 apt-get install -y --no-install-recommends
touch Install.R
Rscript Install.R
python3 -m venv venv
source venv/bin/activate
python3 -m pip install --upgrade pip
cat requirements.txt | grep -v "\#" | xargs -n 1 pip install --no-deps