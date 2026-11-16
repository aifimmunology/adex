# Project Configuration

ADEX uses a JSON configuration file to connect your differential results to an
interactive dashboard. You do not need to write Python code: copy the template,
edit its values in a text editor, and use the same configuration for preprocessing
and application startup.

This guide walks through the sections of
[`config/template.json`](https://github.com/aifimmunology/adex/blob/development/config/template.json).
The examples use Sound Life whole-blood RNA-seq results analyzed with DESeq2.
ADEX reads the **results of differential testing**, not raw sequencing reads,
and does not fit a statistical model itself.

## Before you edit

- Prepare a combined differential-results file in CSV or compressed CSV
  (`.csv.gz`) format, with one row per gene and comparison.
- Open the file's header and note the exact column names. Capitalization,
  punctuation, and spaces matter.
- Choose a working directory. **Relative paths are resolved from the directory
  where you run ADEX, not from the configuration file's location.**
- Save a copy of the template rather than changing the original.

The snippets below show individual sections, not complete configuration files.
The complete example at the end brings them together.

## 1. Application title, links, and help text

The top-level `app` section controls the dashboard's identity and supporting
content:

```json
{
    "app": {
        "app_title": "Sound Life whole blood RNA-Seq analyzed with DESeq2",
        "institute_link": "https://alleninstitute.org/division/immunology",
        "study_overview_link": "https://alleninstitute.org/division/immunology/",
        "modules": {
            "help_page_content": "input-data-examples/deseq2-sound-life-wb-rna-seq/help_page.md",
            "startup_modal_content": "input-data-examples/deseq2-sound-life-wb-rna-seq/startup_modal.md",
            "schema": "tests/schema.json",
            "gene_panel": true,
            "covariate_help": "input-data-examples/deseq2-sound-life-wb-rna-seq/covariate-help.md"
        }
    }
}
```

| Field | How to fill it |
| --- | --- |
| `app_title` | A short title identifying your study and analysis method. It appears in the application. |
| `institute_link` | The website of your institution or research group. Use a valid URL. |
| `study_overview_link` | A valid URL for the study, publication, or project overview. |
| `modules.help_page_content` | Path to a Markdown file containing instructions for your users. |
| `modules.startup_modal_content` | Path to a Markdown file containing the introduction shown at startup. |
| `modules.schema` | A legacy template entry. Setting it does **not** enable configuration validation; use `adex-app --schema path/to/schema.json` if you have a compatible JSON schema. You may omit this entry. |
| `modules.gene_panel` | Set to `true` to show the gene-information panel, or `false` to hide it. External gene annotation requires internet access. |
| `modules.covariate_help` | Path to a Markdown file explaining the comparison dropdowns and their labels. |

For your own study, replace the example title, links, and Markdown paths.
Alternatively, the installed package supplies generic help files at
`assets/markdown/help_page.md`, `assets/markdown/startup_modal.md`, and
`assets/markdown/covariate-help.md`; the application can resolve these packaged
paths when they are not present locally.

## 2. Experimental labels and starting selections

All analysis-related settings live under the top-level **`adex`** key.
Start with its `experiment` section:

```json
{
    "experiment": {
        "covariates": ["group1", "group2", "contrast"],
        "default_features": {
            "group1": "LPS",
            "group2": "Null",
            "contrast": "geo.stimulation"
        },
        "default_gene": "TSPAN6"
    }
}
```

### What is a covariate?

A covariate is a variable describing your experiment or comparison. In ADEX,
it is a **column of labels in the differential-results table** that helps
identify which test a row belongs to. Users select those labels with dropdowns.

For example:

| gene | group1 | group2 | contrast | log2FoldChange | padj |
| --- | --- | --- | --- | ---: | ---: |
| TSPAN6 | LPS | Null | **geo.stimulation** | **-0.155** | **0.477** |
| DPM1 | LPS | Null | **geo.stimulation** | **0.065** | **0.0447** |
| FGR | PolyIC | Null | **geo.stimulation** | **1.545** | **1.03e-265** |

Here, `group1` and `group2` name the populations being compared.
`contrast` identifies the variable tested. `Null` is the example's literal
control label, not a missing value or JSON `null`.

These settings do **not** instruct ADEX to adjust a model for those variables.
Any statistical adjustment for donor, age, batch, or other factors must
already have been performed by the differential-testing software.

### What can be a covariate?

Covariates can often be thought of as independent variables that describe
measurable aspects of an experiment, such as treatment, cell type, or time
point. In ADEX, however, a covariate can also describe **how an analysis was
performed**, rather than a biological measurement.

For example, you can label results with the differential program used
(`DESeq2`, `edgeR`, or `limma`), whether a term such as batch was included in
or excluded from the differential model, or another analysis choice you want
to explore.

Think of these labels as **tags attached to your differential results**.
As long as you accurately tag the results in input-table columns and list
those columns in `covariates`, ADEX can parse and organize them for exploration.
Include enough tags to distinguish the analyses so that each gene has at most
one row for any given combination of covariate values.

### Covariate order matters

```{important}
As described in the
[README](https://github.com/aifimmunology/adex/blob/development/README.md#1-project-configuration-file-required),
the order in `covariates` has a specific meaning:

1. **First:** the right-hand group in the volcano plot.
2. **Second:** the left-hand group in the volcano plot.
3. **Remaining entries:** other labels, such as cell type, contrast, or method.
```

For `["group1", "group2", "contrast"]`, `group1` is the right-hand group and
`group2` is the left-hand group. Make sure the input fold change is oriented
consistently: positive values should mean higher expression in `group1`
relative to `group2`. In the example, positive values mean higher expression
in LPS than in Null. Swapping the covariate order does **not** recalculate or
reverse the input fold changes.

This is the order of the names in the configuration list, not the physical
order of columns in the CSV. Keep covariate names, values, and ordering
consistent across differential and optional GSEA inputs/configuration, and
rerun preprocessing if you change the list.

| Field | How to fill it |
| --- | --- |
| `covariates` | An ordered list of exact input-column names, following the group ordering above. |
| `default_features` | One starting value for each covariate. Choose a **combination that actually occurs together** in your results, not just values that exist separately. |
| `default_gene` | An identifier present in the configured gene column. Use a gene symbol if the file uses symbols, or an Ensembl ID if it uses Ensembl IDs. |

For Sound Life, `LPS`, `Null`, and `geo.stimulation` select an LPS-versus-control
test on startup. They are case-sensitive labels from the results file.

## 3. Differential-results input and column mapping

Under `adex.preprocess`, configure the input table:

```json
{
    "preprocess": {
        "differential": {
            "file": "assets/data/deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz",
            "no-means": false,
            "adjp_cutoff": 0.05,
            "cell_type_annotation": {
                "file": ""
            },
            "columns": {
                "gene_col": "gene",
                "padj_col": "padj",
                "lfc_col": "log2FoldChange",
                "mean_col": "baseMean"
            }
        }
    }
}
```

The section name **`differential`** is used for differential results regardless
of the statistical program. Set the column mappings to match the output format;
the key identifies the type of data, not the method used to analyze it.

| Field | How to fill it |
| --- | --- |
| `file` | Path to your combined differential-results `.csv` or `.csv.gz`. This is not a raw count matrix. |
| `no-means` | Keep `false` for the supported template workflow. The current differential preprocessor does not use this flag to skip mean processing: a valid `mean_col` is still required. |
| `adjp_cutoff` | Adjusted p-value threshold for precomputed counts of up- and down-regulated genes, usually `0.05`. These summaries use adjusted p-value **less than** this cutoff and the sign of the fold change. Rerun preprocessing after changing it. |
| `cell_type_annotation.file` | Leave as `""` when not using the optional colored summary plot. Otherwise provide a CSV with the grouping column named by `summaries_plot.vary_covariate`, plus `Color` and `Order` columns for display. |
| `columns.gene_col` | Exact header for the gene or feature identifier. |
| `columns.padj_col` | Exact header for the multiple-testing-adjusted p-value, not the unadjusted p-value. |
| `columns.lfc_col` | Exact header for the log2 fold change, oriented as first group relative to second group. |
| `columns.mean_col` | Exact header for the mean-expression summary. ADEX currently applies a log2 transformation when writing its MA-plot means. |

The keys on the left are fixed ADEX settings; the values on the right must match
your file's headers. Common statistical column names are:

| Program | Adjusted p-value | Log2 fold change | Expression summary |
| --- | --- | --- | --- |
| DESeq2 / PyDESeq2 | `padj` | `log2FoldChange` | `baseMean` |
| edgeR | `FDR` | `logFC` | `logCPM` |
| limma | `adj.P.Val` | `logFC` | `AveExpr` |

## 4. Visualization options

Under `adex.data.differential`, `specifications` selects which views to display:

```json
{
    "specifications": {
        "data_type": "deg",
        "file_type": "parquet",
        "ma_plot": true,
        "deg_by_covariates": true,
        "summaries_plot": {
            "make": false,
            "const_covariates": ["group1", "group2"],
            "vary_covariate": ["contrast"]
        }
    }
}
```

| Field | How to fill it |
| --- | --- |
| `data_type` | Keep `"deg"` for differential-feature results. |
| `file_type` | Keep `"parquet"` to read the files generated by `adex-preprocess`. This describes processed outputs, not the input CSV. |
| `ma_plot` | `true` displays the mean-expression-versus-fold-change plot; `false` hides it. Hiding it does not remove the preprocessor's requirement for a mean column. |
| `deg_by_covariates` | `true` enables the differential-results view across covariate combinations; set `false` to omit that optional view. |
| `summaries_plot.make` | Set `false` for a basic project. Set `true` only after preparing the grouping and color annotation for the optional up/down gene-count plot. |
| `summaries_plot.const_covariates` | Covariates held fixed when comparing counts across the varying covariate, for example `["group1", "group2"]`. |
| `summaries_plot.vary_covariate` | A list containing the single covariate to compare along the summary plot, for example `["contrast"]`. Keep this nonempty even when `make` is `false`; preprocessing reads its first entry. |

## 5. Locations of processed files

The `files` section sits next to `specifications` under `adex.data.differential`:

```json
{
    "files": {
        "adjp": ".adex/differential/adjp.parquet",
        "log2fc": ".adex/differential/log2fc.parquet",
        "t_adjp": ".adex/differential/t-adjp.parquet",
        "t_log2fc": ".adex/differential/t-log2fc.parquet",
        "meta": ".adex/differential/meta.parquet",
        "means": ".adex/differential/means.parquet",
        "summaries": ".adex/differential/summaries.parquet",
        "deg": ".adex/differential/deg.parquet"
    }
}
```

| Field | File contents |
| --- | --- |
| `adjp` | Adjusted p-values, organized by gene and comparison. |
| `log2fc` | Log2 fold changes, organized by gene and comparison. |
| `t_adjp` | The adjusted p-value matrix transposed so comparisons are rows. |
| `t_log2fc` | The fold-change matrix transposed so comparisons are rows. |
| `meta` | The mapping between comparison identifiers and their covariate labels. |
| `means` | Log2-transformed expression summaries for the MA plot. |
| `summaries` | Numbers of tested, up-regulated, and down-regulated genes for each comparison. |

**These paths are generated by `adex-preprocess` for the app to read.** Omit
`adex.data.differential.files` from the input configuration. Set
`adex.preprocess.outdir` to choose the parent output folder (default: `.adex`),
or override it with `adex-preprocess --outdir results`. The command saves the
selected folder and generated paths back to the configuration, including when
enrichment is not enabled. Existing differential file paths are replaced.
Preprocessing creates missing folders. Relative paths are resolved from your
working directory; absolute paths are also supported.

Give each independent project or method distinct output paths, or use separate
working directories, to avoid overwriting another analysis. Use the same
configuration for preprocessing and app startup.

## Optional analyses

The template is sufficient for differential-results exploration. Leave out
`enrichment` and `pseudobulk` sections unless you have the corresponding inputs.
For pathway results, see the [enrichment input guide](../data_input_format/enrichment.md).
The covariate labels must remain consistent with the differential results.

## Complete toy example: Sound Life whole-blood RNA-seq

The following is the complete current template, shown directly from the source
file. Save a copy as **`sound-life-wb-rna-seq.template.json`** in the repository
root. It uses the supplied Sound Life example results and starts with **LPS
versus Null** for `geo.stimulation`, displaying `TSPAN6`.

```{literalinclude} ../../config/template.json
:language: json
:caption: sound-life-wb-rna-seq.template.json
```

The `schema` entry and disabled summary-plot placeholders are retained here to
show the template exactly as distributed; their limitations are explained
above. This example does not require the file named in `modules.schema`.

To try it, make sure the Sound Life input file is present under `assets/data`
and the Markdown files under `input-data-examples/deseq2-sound-life-wb-rna-seq`;
both ship with the repository. Alternatively, run `adex-init` to scaffold a
self-contained, ready-to-run copy of this example in any directory (see
[Quick Start](../quick_start.md)). Use this directory layout:

```text
project-root/
    sound-life-wb-rna-seq.template.json
    assets/
        data/
            deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz
    input-data-examples/
        deseq2-sound-life-wb-rna-seq/
            help_page.md
            startup_modal.md
            covariate-help.md
```

From `project-root`, with ADEX installed, validate the JSON syntax, preprocess,
and start the app:

```bash
python -m json.tool sound-life-wb-rna-seq.template.json > /dev/null
adex-preprocess --config sound-life-wb-rna-seq.template.json
adex-app --config sound-life-wb-rna-seq.template.json
```

The first command checks JSON syntax only, not whether paths, column names,
or starting selections are valid. Stop and resolve any preprocessing errors
before starting the app.

Open **http://localhost:8050** in your browser and check that the title,
comparison labels, and gene match the configuration. Press **Ctrl+C** in the
terminal to stop the server. The entry point listens on all network interfaces
on port 8050; use a trusted environment rather than exposing it as an
unauthenticated public service.

After changing input files, column mappings, covariates, or preprocessing
thresholds, rerun preprocessing and restart the app using the same working
directory and configuration.
