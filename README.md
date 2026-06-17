# sc-deg-explorer

A [Plotly Dash](https://dash.plotly.com/) web application for interactively exploring **Differentially Expressed Genes (DEGs)** from single-cell RNA sequencing experiments. Built on top of [Allen Dash Modules (ADM)](libs/allen_dash_modules/README.md), the app provides a configurable, dataset-agnostic interface that can be pointed at new datasets simply by swapping a JSON configuration file — no code changes required.

## Table of Contents

1. [Purpose](#purpose)
2. [Expected inputs](#expected-inputs)
3. [Example output](#example-output)
3. [Usage](#usage)
4. [Configuration](#configuration)

## Purpose
sc-deg-explorer is designed to make DEG results from single-cell pseudobulk analyses immediately accessible to wet-lab and computational scientists alike. After running a DESeq2-based differential expression pipeline, users can point this app at the output files and interactively:

- **Explore DEGs** through interactive volcano plots, MA plots, and per-covariate DEG views.
- **Investigate gene expression** for any selected gene using pseudo-bulk box plots stratified by donor, condition, or cell type.
- **Analyze pathway enrichment** results via GSEA volcano plots and pathway selection dropdowns.
- **Filter by cell type and experimental covariates** (e.g., day, treatment, cytokine) using sidebar dropdowns that dynamically update all plots.
- **Browse gene panels** to quickly navigate to genes of interest.

The app is designed to be deployed as an internal data portal, enabling research teams to rapidly iterate on hypotheses without writing additional analysis code.

## Expected inputs

The major inputs to the program are:
1. A configuration file **`config/template.json`** manually filled with project-specific information. The configuration file will contain documentation snippets in "_comments" keys to facilitate its completion.
2. A series of input data files with specific data formats. The details are outlined below:

<details open>
<summary><strong>[Required]: Differential results from tools like DESeq2</strong></summary>

Add detailed documentation here, such as required columns, accepted file formats, and expected preprocessing assumptions.

</details>

<details>
<summary><strong>[Optional]: Enrichment results from GSEA</strong></summary>

Add detailed documentation here, such as required fields, significance thresholds, and pathway source notes.

</details>

<details>
<summary><strong>[Optional]: Pseudobulk gene expression</strong></summary>

Add detailed documentation here, such as grouping strategy, normalization expectations, and schema details.

</details>

### Expected output files

The pipeline produces Parquet files that are scanned, selected, filtered, and collected to be served to the user's front-end.

```
results/
├── deg
│   ├── adjp.parquet
│   ├── deg.parquet
│   ├── log2fc.parquet
│   ├── means.parquet
│   ├── meta.parquet
│   ├── summaries.parquet
│   ├── t-adjp.parquet
│   └── t-log2fc.parquet
└── gsea
    ├── {gsea source}_meta.parquet
    ├── {gsea source}_summaries.parquet
    ├── {gsea source}.parquet
    ...
```

## Usage

This project requires uv to be installed.

```bash
# 1. install dependencies
$ uv sync

# 2. manually fill out config/template.json with project-specific details.

# 3. preprocess data
$ uv run preprocess.py --config config/template.json

# 4. start data app
$ uv run deg.py --config config/template.json
```

## Example Output
The following screenshot is an example of a working app. After starting the app, it can be accessed via the following URL: `http://0.0.0.0:8050/`

![MA Plot](assets/images/screenshot.png)

## Test build with Docker
Local builds with Docker can be helpful before deploying to a remote server for production.
```bash
docker build --platform=linux/arm64/v8 -t rheumatoid-arthritis . # 'rheumatoid-arthritis' can be any string
docker run -p 8050:8050 rheumatoid-arthritis
```

The app will be available at `http://localhost:8050`.
