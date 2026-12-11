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
# create configuration, supporting files, and example dataset in the current directory
adex-init

# preprocess the data to export parquet files
adex-preprocess

# start the application with the same configuration file, and visit http://localhost:8050/ in your local browser
adex-app
```

Both commands use `--config` when provided, otherwise `template.json` in the
current directory. They do not fall back to another configuration. If it is missing,
run `adex-init` or provide `--config`.

Processed files are written to `adex.preprocess.outdir` (default `.adex`); see
[Project Configuration](input_files/config.md#5-locations-of-processed-files).

Use **General Settings** in the settings gear to choose whether to display the
startup message when the app loads. The choice is saved in your browser and
applies the next time you open or reload the app.

Use the settings gear and **Color Options** to enter six-digit hex colors for
background (down-regulated) and foreground (up-regulated) points. Select
**Submit** to apply both colors to the volcano, MA, GSEA volcano, and DEG by
all covariates plots. Gray continues to indicate non-significant results.

## Start your own project

Edit the generated `template.json` so that `adex.preprocess.differential.file`
points at your own combined differential-results file, set `species`, update the
covariates and default selections to match your experiment, and customize the generated
Markdown files. Then rerun `adex-preprocess` and `adex-app` with your edited
configuration.
