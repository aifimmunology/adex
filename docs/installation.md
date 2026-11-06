# Installation

## pip

```bash
pip install adex
```

## uv

```bash
# start a new uv project in a clean directory
uv init

# install adex
uv add adex
```

## pixi

```bash
# start a new pixi project in a clean directory
pixi init

# add python
pixi add python

# install adex
pixi add --pypi adex
```

## conda

The following commands can use mamba in place of conda.

```bash
# create new conda environment
conda create -n my_env python
conda activate my_env

# make sure the correct pip is being used.
# should match the following: path/to/conda/prefix/envs/my_env/bin/pip
which pip

# install adex via pip
pip install adex
```

## Confirm installation

```bash
adex-preprocess --version # example output: v0.1.3
adex-preprocess -h

adex-app --version # example output: v0.1.3
adex-app -h
```
