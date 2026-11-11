#!/bin/bash

filepath=$(dirname "$APP_FILEPATH")
filename=$(basename "$APP_FILEPATH")

cd $filepath
pixi run python3 $filename