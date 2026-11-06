# Enrichment Results

## Gene Set Enrichment / Over-Representation Analysis

This guide shows how to add pathway-enrichment results to an ADEX project,
one configuration section at a time. ADEX displays **existing GSEA results**;
it does not run fGSEA, rank genes, or calculate enrichment scores. Since the inputs and results of Over-Representation Analysis
is similar to GSEA, this tutorial should work be interchangeable for both methods.

Start with a working differential-results configuration as described in
[Project Configuration](../input_files/config.md). The current
[`config/template.json`](https://github.com/aifimmunology/adex/blob/development/config/template.json)
contains differential-results settings only. The GSEA snippets below are
**additions to your copy of that template**, not sections already present in it.
Keep the existing `app`, `adex.experiment`, and differential-results settings.

### 1. Prepare a combined pathway-results table

Export your enrichment results as a **tab-separated file**, either `.tsv` or
`.tsv.gz`. Combine the pathways and comparisons you want to explore in this
one file. If you use multiple pathway collections, put them in the same file
and identify each collection in a `Source` column.

For example, the following are illustrative values, not calculated Sound Life
results. Bolded columns represent covariate columns.

| Pathway | Source | adjP | NES | leadingEdge | group1 | group2 | contrast |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| HALLMARK_INFLAMMATORY_RESPONSE | Hallmark | 0.001 | 2.1 | IL6;CCL2;NFKB1 | **LPS** | **Null** | **geo.stimulation** |
| HALLMARK_INTERFERON_GAMMA_RESPONSE | Hallmark | 0.02 | 1.6 | STAT1;IRF1 | **LPS** | **Null** | **geo.stimulation** |

Each row represents one pathway tested in one comparison. Include:

- The pathway identifier and pathway collection.
- An adjusted p-value and normalized enrichment score (NES).
- Leading-edge genes, stored as **semicolon-separated identifiers** in a
  single cell, not an R list or a Python list.
- Every covariate column listed in `adex.experiment.covariates`.

When exporting from R, convert a list-valued `leadingEdge` column to
semicolon-separated text before writing the TSV. Keep gene identifiers
consistent with your differential-results table and pathway library so ADEX
can connect pathway members to genes.

```{important}
Use the exact headers **`Pathway`**, **`Source`**, and **`leadingEdge`** for
these three columns in the current release. Although the configuration has
mapping fields for them, parts of preprocessing and the dashboard still
expect these literal names. Rename the input headers if necessary.
```

Do not replace missing adjusted p-values or NES values with zero.
The current GSEA preprocessor drops rows with null values in the selected
columns, so check missing values before interpreting the displayed pathway
counts.

### 2. Match the experimental labels

Keep the shared experiment section under `adex`. For the Sound Life example,
it looks like this:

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

| Field | How to fill it for GSEA |
| --- | --- |
| `covariates` | Use the same ordered list as for differential results. Every listed column must also be present in the GSEA TSV. |
| `default_features` | Choose labels identifying a comparison available in both result types, such as `LPS`, `Null`, and `geo.stimulation`. |
| `default_gene` | Keep a gene identifier from the differential-results file, not a pathway name. Pathways have their own selector. |

Covariates are tags identifying your tests. They can describe biological
variables, such as cell type, or analysis choices, such as differential
program or model specification. If those tags distinguish your differential
analyses, carry them into the corresponding GSEA results too.

```{important}
Covariate order matters: the first covariate identifies the right-hand
comparison group, and the second identifies the left-hand group. Put other
tags after these two. Use the same names, values, and order for differential
and GSEA results.
```

For a ranking oriented toward higher expression in `group1` relative to
`group2`, positive NES indicates enrichment toward the `group1` end of that
ranking; negative NES indicates enrichment toward the opposite end.
Check the direction used to generate your ranked list. Changing labels in
ADEX does not reverse NES or repeat the enrichment analysis.

### 3. Add the enrichment preprocessing section

Inside `adex.preprocess`, add `enrichment` **alongside**, not inside, `differential`:

```json
{
    "enrichment": {
        "file": "data/my-study/gsea-results.tsv.gz",
        "gmt": "config/gmt/msigdb-all-pathways.json.gz",
        "adjp_col": "adjP",
        "nes_col": "NES",
        "pathway_col": "Pathway",
        "source_col": "Source",
        "leading_edge_col": "leadingEdge",
        "adjp_cutoff": 0.05,
        "nes_cutoff": 1
    }
}
```

This is a fragment: copy the `"enrichment": {...}` entry into your existing
`preprocess` object, adding a comma after the preceding `differential` entry.
Do not replace the differential-results configuration.

| Field | What to enter |
| --- | --- |
| `file` | Path to the combined tab-separated GSEA results, optionally gzip-compressed. A comma-separated CSV is not accepted by this reader. |
| `gmt` | Path to a pathway-gene-set library in ADEX's JSON format, either `.json` or `.json.gz`. See the next section. |
| `adjp_col` | Exact header for the adjusted p-value, for example `adjP` or fGSEA's `padj`. Do not map the raw p-value here. |
| `nes_col` | Exact header for the normalized enrichment score, usually `NES`. Use NES, not the unnormalized enrichment score. |
| `pathway_col` | Use `"Pathway"` and ensure that header exists in the TSV. |
| `source_col` | Use `"Source"`. Each value identifies a collection such as `Hallmark` or `Reactome`; these values populate the source selector. |
| `leading_edge_col` | Use `"leadingEdge"` for the semicolon-separated leading-edge genes. |
| `adjp_cutoff` | Adjusted p-value threshold used to summarize enriched pathways, commonly `0.05`. |
| `nes_cutoff` | Positive NES magnitude threshold for the summaries, for example `1`. Up-enriched pathways must have NES greater than this value; down-enriched pathways must have NES less than its negative. |

The summary counts require **both** adjusted p-value below `adjp_cutoff` and
NES beyond the positive or negative `nes_cutoff`. These are strict
comparisons, not inclusive boundaries. The thresholds summarize supplied
results; they do not recalculate enrichment. Rerun preprocessing after changing
them.

All paths are resolved from the directory where you run the commands, not
from the configuration file's directory. Use absolute paths if that is easier.

### 4. Supply pathway membership in JSON format

Despite the setting's name, `gmt` does **not** read a conventional tab-delimited
`.gmt` file. It reads a JSON object keyed by pathway identifier. Each pathway
must have a `geneSymbols` list:

```json
{
    "HALLMARK_INFLAMMATORY_RESPONSE": {
        "geneSymbols": ["IL6", "CCL2", "NFKB1"]
    },
    "HALLMARK_INTERFERON_GAMMA_RESPONSE": {
        "geneSymbols": ["STAT1", "IRF1"]
    }
}
```

This small example illustrates the file structure only; its gene lists are
not complete biological pathway definitions. For scientific interpretation,
use the full gene sets used for your enrichment analysis.

| Part | How to fill it |
| --- | --- |
| Outer keys | Exact pathway identifiers matching `Pathway` values in your results. |
| `geneSymbols` | A JSON list of all gene members for that pathway. Keep the key name even if your project uses a different identifier convention. |

The library supplies the **full pathway membership**, while `leadingEdge`
contains the subset contributing to enrichment in a particular comparison.
The dashboard lets users switch between these two gene sets.

The repository includes pathway JSON libraries under
[`config/gmt`](https://github.com/aifimmunology/adex/tree/development/config/gmt).
Use a library appropriate for your organism, gene identifiers, collection, and
analysis version. A standalone pip installation may not contain the example
library at your working-directory path; obtain the file and set `gmt` to its
actual location.

If a result's pathway identifier is absent from the library, preprocessing
prints a warning and leaves its full-membership field empty. Its leading-edge
genes still come from the results table. Resolve unexpected mismatches rather
than assuming the pathway has no members.

### 5. Let preprocessing create the enrichment output configuration

You do **not** need to fill in `adex.data.enrichment` before the first run.
After reading `adex.preprocess.enrichment`, `adex-preprocess` adds the following
section under `adex.data` automatically:

```json
{
    "enrichment": {
        "specifications": {
            "file_type": "parquet"
        },
        "files": {
            "results": ".adex/gsea/results.parquet",
            "meta": ".adex/gsea/meta.parquet",
            "summaries": ".adex/gsea/summaries.parquet"
        }
    }
}
```

| Field | Purpose |
| --- | --- |
| `specifications.file_type` | Identifies the generated output format as Parquet. |
| `files.results` | All processed pathway results, with comparison tags, pathway labels, and gene membership. |
| `files.meta` | Pathway identifiers, display labels, collections, and full gene membership. |
| `files.summaries` | Numbers of tested, up-enriched, and down-enriched pathways grouped by comparison covariates across the combined input. |

```{important}
Enrichment preprocessing **rewrites the configuration file you pass to it**,
replacing `adex.data.enrichment` with the generated file locations. Save a backup
before the first run, and make sure the configuration is writable.
```

Unlike the configurable differential-output paths, the current GSEA entry
point writes to `.adex/gsea` in the working directory and records those paths
in the configuration. Editing `adex.data.enrichment.files` beforehand does not
redirect GSEA preprocessing. Use separate working directories for independent
projects to avoid overwriting these files.

All pathway collections remain in **one results file**, with the source
selector filtering them in the app. Older example configurations may list
separate files per collection; the current preprocessor replaces that layout
with the combined-file section above.

### 6. Preprocess and launch your project

Save your edited configuration as `config/my-study.json`, with the existing
differential settings and the new `adex.preprocess.enrichment` entry. From your chosen
working directory, run:

```bash
python -m json.tool config/my-study.json > /dev/null
adex-preprocess --config config/my-study.json
adex-app --config config/my-study.json
```

The first command checks JSON syntax only. Preprocessing runs both the
differential and GSEA steps; it is not a standalone GSEA analysis command.
Stop and resolve errors before launching the app.

Open **http://localhost:8050** and check:

1. The experimental dropdowns select the intended comparison.
2. The pathway source selector contains the collections in your `Source` column.
3. Selecting a source shows its pathways in the enrichment plot and table.
4. Selecting a pathway exposes its leading-edge genes and full pathway members.
5. Gene identifiers correspond to those used in your differential results.

Leave the terminal running while exploring, and press **Ctrl+C** to stop the
server. Use a trusted environment: the app listens on all network interfaces
on port 8050 and does not provide authentication.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| GSEA preprocessing does not run | Put `enrichment` under `adex.preprocess`, alongside `differential`, and pass the edited configuration to the command. |
| A column cannot be found | Check TSV separators, exact headers, every covariate column, and the current requirement for `Pathway`, `Source`, and `leadingEdge`. |
| The pathway library cannot be read | Supply JSON or gzip-compressed JSON, not a tab-delimited GMT file, and check the `geneSymbols` structure. |
| Pathways are missing from the membership library | Match pathway identifiers exactly and use the library version used in your analysis. |
| A comparison has no pathways | Check the covariate labels in both input files and whether null values caused GSEA rows to be dropped. |
| Pathway genes do not connect to differential results | Use consistent gene identifiers; gene symbols and Ensembl IDs are not automatically interchangeable. |
| Custom enrichment output paths were replaced | The current preprocessor generates `.adex/gsea` paths and rewrites `adex.data.enrichment`; use those generated settings. |
