# ADEX: Allen Differential EXplorer

![](https://raw.githubusercontent.com/aifimmunology/adex/development/docs/_static/myeloma-bone-deseq2.png)

[![PyPI version](https://img.shields.io/pypi/v/ADEX)](https://pypi.org/project/ADEX/)
[![Monthly downloads](https://img.shields.io/pypi/dm/ADEX)](https://pypistats.org/packages/adex)
[![License](https://img.shields.io/badge/License-Allen%20Institute%20Software%20License-blue)](LICENSE)
[![Maintainer](https://img.shields.io/badge/Maintainer-gartician-blue)](https://github.com/gartician)

ADEX allows life scientists to interactively and efficiently explore large volumes of differential features (genes, peaks, etc.) with minimal coding experience. Given the results of one or (more often) several differential tests and a configuration file, ADEX enable users to:

- **Explore DEGs** through interactive volcano plots, MA plots, and per-covariate DEG views.
- **Investigate gene expression** for any selected gene using pseudo-bulk box plots stratified by donor, condition, or cell type.
- **Analyze pathway enrichment** results (GSEA or ORA) via volcano plots and pathway selection dropdowns.
- **Filter by cell type and experimental covariates** (e.g., day, treatment, cytokine) using sidebar dropdowns that dynamically update all plots.
- **Browse gene panels** to quickly navigate to genes of interest.

ADEX was built upon [Python](https://www.python.org/) and [Dash](https://dash.plotly.com/), and installation is conveniently facilitated by tools like [pip](https://pypi.org/project/pip/) and [uv](https://docs.astral.sh/uv/). The package itself is hosted by [PyPI](https://pypi.org/project/ADEX). A complete documentation site with examples and user guide is available [here](https://crispy-adventure-qqm5lyk.pages.github.io/).

---

## Data input

Prepare a project folder containing your configuration file and input data. Run `adex-init` (see [Usage](#usage)) to scaffold a ready-to-run example project you can use as a guide.

### 1. Project configuration file [required]

Start with [config/template.json](config/template.json) and save a project-specific copy. You can edit JSON in a text editor; no Python programming is needed. In the copy:

- Set `app_title` to the title you want displayed in the dashboard.
- Under `adex.experiment`, set `species` to `human` or `mouse`, and list the names of the experimental variables (covariates) in `covariates`. Each name must match a column in your input file exactly. Set `default_features` to values that occur in those columns, and `default_gene` to a gene or feature in your data.
- Under `adex.preprocess.differential`, set `file` to your differential-results file and update the four `columns` values to the exact headers used for the feature/gene, adjusted p-value, log fold change, and mean-expression columns.
- Choose `adjp_cutoff` for the adjusted p-value threshold used to summarize significant results.

File paths are read from the directory where you run the commands below. Use paths relative to that directory, or provide absolute paths. The configuration template has example values; replace them with values and paths from your own study.

> [!IMPORTANT]
> **Covariate order matters:** the first covariate is the right-hand group in a volcano plot and the second is the left-hand group. Include any other variables, such as cell type, contrast, or analysis method, after those. Covariate names and values must be consistent across differential and enrichment input files.

### Modified differential results file [required]

Provide one comma-separated results file (`.csv` or `.csv.gz`) containing the results for all comparisons you want to explore. It should have one row per tested feature and comparison, with:

- A feature or gene identifier column.
- Adjusted p-value, log fold change, and mean-expression columns.
- One column for each covariate named in `experiment.covariates`. These columns identify the comparison or experimental condition for each row.

The following gives an example for a perturbation experiment where whole blood samples were treated with LPS, PolyIC, SEB, and control treatment followed by RNA-Seq and differential results derived from DESeq2 ([example file](https://github.com/aifimmunology/adex/blob/development/assets/data/deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz)).

| gene | baseMean | log2FoldChange | padj | **contrast** | **group1** | **group2** |
|---|---:|---:|---:|---|---|---|
| TSPAN6 | 8.336 | -0.155 | 0.477 | **geo.stimulation** | **LPS** | **Null** |
| DPM1 | 173.349 | 0.065 | 0.0447 | **geo.stimulation** | **LPS** | **Null** |
| SCYL3 | 85.631 | 0.308 | 3.72e-12 | **geo.stimulation** | **PolyIC** | **Null** |
| C1orf112 | 13.995 | -0.071 | 0.593 | **geo.stimulation** | **PolyIC** | **Null** |
| FGR | 3168.258 | 1.545 | 1.03e-265 | **geo.stimulation** | **PolyIC** | **Null** |
...

In your project configuration, set `adex.preprocess.differential.columns` to the exact column headers in your file. For the example table above, the section looks like this:

```json
"columns": {
  "gene_col": "gene",
  "padj_col": "padj",
  "lfc_col": "log2FoldChange",
  "mean_col": "baseMean"
}
```

The keys on the left are ADEX settings; the values on the right must match the corresponding input-file headers, including capitalization. The covariate names (`contrast`, `group1`, and `group2` in this example) are configured separately in `adex.experiment.covariates`.



```json
"adex": {
  "experiment": {
    "covariates": ["group1", "group2", "contrast"]
  }
}
```

### Enrichment results [optional]

To show pathway-enrichment results (GSEA or ORA), provide a tab-separated file (`.tsv` or `.tsv.gz`) with adjusted p-value, normalized enrichment score (NES), pathway name, pathway collection, and leading-edge genes, plus the same covariate columns used for the differential results. Add an `enrichment` section under `adex.preprocess` that maps these columns; pathway gene sets are downloaded automatically during preprocessing. See [the enrichment input format guide](docs/data_input_format/enrichment.md).

If you do not have enrichment results, leave out the `enrichment` section; differential-results exploration does not require it.

---

## Data output

Preprocessing writes Parquet files under `adex.preprocess.outdir` (default `.adex`, overridable with `adex-preprocess --outdir`), and the dashboard reads them from the same folder. You do not list or edit these files. See [Project Configuration](docs/input_files/config.md#5-locations-of-processed-files) for details.

```
.adex/
├── differential/
│   ├── adjp.parquet
│   ├── deg.parquet
│   ├── log2fc.parquet
│   ├── means.parquet
│   ├── meta.parquet
│   ├── summaries.parquet
│   ├── t-adjp.parquet
│   └── t-log2fc.parquet
├── enrichment/           # created only when enrichment is configured
│   ├── results.parquet
│   ├── meta.parquet
│   └── summaries.parquet
└── databases/            # downloaded gene sets and gene aliases, with enrichment
```

---

## Usage

You need Python 3.13 or newer. Open a terminal in your project folder (the folder containing your project config), then install ADEX:

```bash
python -m pip install ADEX
```

To scaffold a new project, generate starter templates (`template.json`, `help_page.md`, `startup_modal.md`, and `covariate-help.md`) plus a bundled example dataset in the current directory:

```bash
adex-init                # create the templates in the current directory
adex-init --dir my-study # write the templates to another directory
```

Both `adex-preprocess` and `adex-app` use `--config` when provided, otherwise
`template.json` in the current directory. They do not fall back to another
configuration; run
`adex-init` if no local configuration exists.

Replace `config/my-study.json` below with the path to your edited configuration file. Run preprocessing once after preparing or changing your input files or config:

```bash
adex-preprocess --config config/my-study.json
```

After preprocessing finishes, start the dashboard in the same project folder:

```bash
adex-app --config config/my-study.json
```

Open [http://localhost:8050](http://localhost:8050) in your web browser. Keep the terminal running while you use the dashboard; press `Ctrl+C` there to stop it. If port 8050 is already in use, stop the other application using it before starting ADEX.

---

## Example screenshot

![IL6 Screenshot](https://raw.githubusercontent.com/aifimmunology/adex/development/assets/images/screenshot.png)

---

## Docker

The repository includes a Dockerfile as a starting point for container-based development or deployment. A study-specific container must have your configuration, input data, and preprocessed `.adex` files available, and must start the app with your configuration. For an initial local setup, use the steps in [Usage](#usage); the Docker image is not preconfigured with your study data.
