# Quick Start

## What's the big-picture idea?

![Default columns from e.g. DESeq2, with five example genes.](_static/quick-start-step-1.svg)

![Append light-blue covariate columns to each test's results; cascading tables represent many tests.](_static/quick-start-step-2.svg)

![Combine all tagged results into one CSV.GZ file, then use an ADEX configuration JSON to preprocess and launch.](_static/quick-start-step-3.svg)

![ADEX running on a computer screen with covariate filters, plots, and a results table.](_static/quick-start-step-4.svg)

See [this page](data_input_format/differential.md) for full details on input data format, and this page for [project configuration](input_files/config.md) .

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
