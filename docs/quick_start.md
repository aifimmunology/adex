# Quick Start

## Confirm installation

```bash
adex-preprocess --version # example output: v0.1.3
adex-preprocess -h

adex-app --version # example output: v0.1.3
adex-app -h
```

## Download example data

```bash
mkdir -p input-data-examples/deseq2-sound-life-wb-rna-seq

wget -O adex-development.zip https://codeload.github.com/aifimmunology/adex/zip/refs/heads/development \
  && unzip -q adex-development.zip 'adex-development/input-data-examples/deseq2-sound-life-wb-rna-seq/*'
```

## Preprocess and app startup

```bash
# establish configuration file
CONFIG_FILE="input-data-examples/deseq2-sound-life-wb-rna-seq/deseq2-sound-life-wb-rna-seq-template.json"

# preprocess the data to export parquet files
adex-preprocess --config $CONFIG_FILE

# start the application with the same configuration file
adex-app --config $CONFIG_FILE
```

If `--config` is omitted, ADEX uses `config/template.json` in the current directory when present; otherwise, it falls back to the packaged template.
