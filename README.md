# sc-deg-explorer

A [Plotly Dash](https://dash.plotly.com/) web application for interactively exploring **Differentially Expressed Genes (DEGs)** from single-cell RNA sequencing experiments. Built on top of [Allen Dash Modules (ADM)](libs/allen_dash_modules/README.md), the app provides a configurable, dataset-agnostic interface that can be pointed at new datasets simply by swapping a JSON configuration file — no code changes required.

## Table of Contents

1. [Purpose](#purpose)
2. [Screenshots](#screenshots)
3. [Data Pre-Processing](#data-pre-processing)
4. [Quick Start](#quick-start)
5. [Configuration](#configuration)

---

## Purpose

sc-deg-explorer is designed to make DEG results from single-cell pseudobulk analyses immediately accessible to wet-lab and computational scientists alike. After running a DESeq2-based differential expression pipeline, users can point this app at the output files and interactively:

- **Explore DEGs** through interactive volcano plots, MA plots, and per-covariate DEG views.
- **Investigate gene expression** for any selected gene using pseudo-bulk box plots stratified by donor, condition, or cell type.
- **Analyze pathway enrichment** results via GSEA volcano plots and pathway selection dropdowns.
- **Filter by cell type and experimental covariates** (e.g., day, treatment, cytokine) using sidebar dropdowns that dynamically update all plots.
- **Browse gene panels** to quickly navigate to genes of interest.

The app is designed to be deployed as an internal data portal, enabling research teams to rapidly iterate on hypotheses without writing additional analysis code.

---

## Example Output

![MA Plot](assets/images/screenshot.png)

---

## Data Pre-Processing

The app expects pre-processed output files produced by a DESeq2-based pseudobulk pipeline. For examples of the expected input data format and a reference pipeline implementation, see:

**[DEG-Viewer-Pipeline](https://github.com/aifimmunology/DEG-Viewer-Pipeline)**

> **Note:** The SnakeMake workflow format used in that pipeline may change in the future. Always refer to the repository directly for the most up-to-date version.

### Expected input files

The pipeline produces Parquet files that are referenced in the app's JSON configuration. At minimum, the DEG data source requires:

| File key | Description |
|---|---|
| `adjp` | Adjusted p-values per gene × contrast |
| `log2fc` | Log2 fold-change per gene × contrast |
| `meta` | Contrast metadata (foreground/background labels, cell type, etc.) |
| `means` | Mean expression values used for the MA plot |
| `summaries` | Aggregate DEG counts per cell type (optional, for summary plots) |
| `t_adjp` | Transposed adjusted p-value matrix (optional, for cross-covariate views) |
| `t_log2fc` | Transposed fold-change matrix (optional, for cross-covariate views) |

GSEA and pseudo-bulk data sources each have their own file specifications described in the configuration schema.

---

## Quick Start

### Requirements

- Python ≥ 3.13
- [uv](https://github.com/astral-sh/uv) (recommended) or pip

### Install dependencies

```bash
uv sync
```

### Run the app

```bash
python deg.py --config config/reflex.json
```

### Test build with Docker

```bash
docker build --platform=linux/arm64/v8 -t rheumatoid-arthritis . # 'rheumatoid-arthritis' can be any string
docker run -p 8050:8050 rheumatoid-arthritis
```

The app will be available at `http://localhost:8050`.

### Optional arguments

| Flag | Description |
|---|---|
| `-c` / `--config` | Path to an ADM-compatible JSON configuration file |
| `-s` / `--schema` | Path to a JSON schema to validate the configuration against |

---

## Configuration

The app is configured entirely through a JSON file (see [config/reflex.json](config/reflex.json) for an example). Key sections include:

- **`dashboard`** — title, stylesheets, startup modal content, help page, and feature flags.
- **`experiment`** — list of covariate labels and perturbation settings.
- **`data`** — one or more named data sources, each specifying a `data_type` (`deg`, `gsea`, or `pseudobulk`), file paths, and plot options.

Refer to the JSON schema at `tests/schema.json` for the full specification of all supported fields.
