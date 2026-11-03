# Installation

## pip

```bash
pip install git+https://github.com/<org>/<repo>.git
```

Run either command from your project directory, where the configuration and
input data paths in that configuration are available:

```bash
adex-preprocess --config config/template.json
adex-app --config config/template.json
```

Both commands accept `--help` and `--version` (or `-v`). The version flag prints
the command name and installed ADEX package version, then exits without loading
configuration, preprocessing data, or starting the dashboard:

```bash
adex-preprocess --version
adex-app --version
```

The same flags work with `python preprocess.py` and `python app.py`.

If `--config` is omitted, ADEX uses
`config/template.json` in the current directory when present; otherwise, it
falls back to the packaged template.

## uv

```bash
uv add git+https://github.com/<org>/<repo>.git
```

## pixi

```bash
pixi add --pypi "project @ git+https://github.com/<org>/<repo>.git"
```
