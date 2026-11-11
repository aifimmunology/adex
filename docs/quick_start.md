# Quick Start

## What's the big-picture idea?

![Default columns from e.g. DESeq2, with five example genes.](_static/quick-start-step-1.svg)

![Append light-blue covariate columns to each test's results; cascading tables represent many tests.](_static/quick-start-step-2.svg)

![Combine all tagged results into one CSV.GZ file, then use an ADEX configuration JSON to preprocess and launch.](_static/quick-start-step-3.svg)

![ADEX running on a computer screen with covariate filters, plots, and a results table.](_static/quick-start-step-4.svg)

See [this page](data_input_format/differential.md) for full details on input data format, and this page for [project configuration](input_files/config.md) .

## Try the bundled example

The Sound Life example dataset ships inside the ADEX package. Scaffold a
ready-to-run project — a template configuration file (`template.json`), help
page (`help_page.md`), startup modal message (`startup_modal.md`), covariate
help (`covariate-help.md`), and the example dataset
(`deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz`) — with:

```bash
adex-init                # create the templates in the current directory
adex-init --dir my-study # or write the templates to another directory
```

## Preprocess and app startup

The generated configuration already points at the generated files, so
`adex-preprocess` and `adex-app` work immediately from the same directory:

```bash
# preprocess the data to export parquet files
adex-preprocess --config template.json

# start the application with the same configuration file
adex-app --config template.json
```

If `--config` is omitted, ADEX uses `config/template.json` in the current directory when present; otherwise, it falls back to the packaged template.

## Start your own project

Edit the generated `template.json` so that `adex.preprocess.differential.file`
points at your own combined differential-results file, update the covariates
and default selections to match your experiment, and customize the generated
Markdown files. Then rerun `adex-preprocess` and `adex-app` with your edited
configuration.
