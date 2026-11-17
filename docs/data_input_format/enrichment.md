# Enrichment Results

## Gene Set Enrichment/Over-Representation Analysis

This guide shows how to add pathway-enrichment results to an ADEX project,
one configuration section at a time. ADEX displays **existing enrichment results**;
it does not run GSEA, rank genes, or calculate enrichment scores. Since the inputs and results of Over-Representation Analysis
are similar to GSEA, this tutorial applies to both methods.

Start with a working differential-results configuration as described in
[Project Configuration](../input_files/config.md). The snippets below are
**additions to that configuration**. Keep the existing `app`, `adex.experiment`,
and differential-results settings. For a complete working example with
enrichment enabled, see
[`config/sound-life.json`](https://github.com/aifimmunology/adex/blob/development/config/sound-life.json).

### 1. Prepare a combined pathway-results table

Export your enrichment results as a **tab-separated file**, either `.tsv` or
`.tsv.gz`. Combine the pathways and comparisons you want to explore in this
one file. If you use multiple pathway collections, put them in the same file
and identify each collection in a column such as `Source`.

For example, the following are illustrative values, not calculated Sound Life
results. Bolded columns represent covariate columns. The headers match
GSEApy's output, but any headers work once mapped in the configuration.

| Term | Source | FDR q-val | NES | Lead_genes | group1 | group2 | contrast |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| Inflammatory Response | MSigDB_Hallmark_2020 | 0.001 | 2.1 | IL6;CCL2;NFKB1 | **LPS** | **Null** | **geo.stimulation** |
| Interferon Gamma Response | MSigDB_Hallmark_2020 | 0.02 | 1.6 | STAT1;IRF1 | **LPS** | **Null** | **geo.stimulation** |

Each row represents one pathway tested in one comparison. Include:

- The pathway name and the pathway collection it came from.
- An adjusted p-value and normalized enrichment score (NES).
- Leading-edge genes, stored as **semicolon-separated gene symbols** in a
  single cell, not an R list or a Python list.
- Every covariate column listed in `adex.experiment.covariates`.


The collection values matter: ADEX uses them to download each pathway's full
gene membership (see section 4). Use
[Enrichr library names](https://maayanlab.cloud/Enrichr/#libraries) such as
`MSigDB_Hallmark_2020`, `Reactome_2022`, or `KEGG_2021_Human`, and make the
pathway names match that library's terms.

Do not replace missing adjusted p-values or NES values with zero.
Preprocessing drops rows with null values in the selected columns, so check
missing values before interpreting the displayed pathway counts.

### 2. Keep experiment labels consistent

Enrichment reuses the `adex.experiment` section described in
[Project Configuration](../input_files/config.md#2-experimental-labels-and-starting-selections),
including `species`, which selects the organism for gene-set downloads and
gene ID conversion. For enrichment specifically:

- Every column listed in `covariates` must also be present in the enrichment
  TSV, with the same names and values as the differential results.
- `default_features` must identify a comparison present in both files.

For a ranking oriented toward higher expression in `group1` relative to
`group2`, positive NES indicates enrichment toward the `group1` end of that
ranking; negative NES indicates enrichment toward the opposite end.
Check the direction used to generate your ranked list. Changing covariate
order in ADEX does not reverse NES or repeat the enrichment analysis.

### 3. Add the enrichment preprocessing section

Inside `adex.preprocess`, add `enrichment` **alongside**, not inside, `differential`:

```json
{
    "enrichment": {
        "analysis_type": "gsea",
        "file": "data/my-study/gsea-results.tsv.gz",
        "columns": {
            "padj_col": "FDR q-val",
            "es_col": "NES",
            "pathway_col": "Term",
            "source_col": "Source",
            "leading_edge_col": "Lead_genes"
        },
        "adjp_cutoff": 0.05,
        "nes_cutoff": 1.5
    }
}
```

This is a fragment: copy the `"enrichment": {...}` entry into your existing
`preprocess` object, adding a comma after the preceding `differential` entry.
Do not replace the differential-results configuration.

| Field | What to enter |
| --- | --- |
| `analysis_type` | `"gsea"`, `"ora"`, or `"go"`. Sets the title of the enrichment plot. Other values stop the app from starting. |
| `file` | Path to the combined tab-separated results, optionally gzip-compressed. A comma-separated CSV is not accepted by this reader. |
| `columns.padj_col` | Exact header for the adjusted p-value, for example GSEApy's `FDR q-val` or fGSEA's `padj`. Do not map the raw p-value here. |
| `columns.es_col` | Exact header for the normalized enrichment score, usually `NES`. Use NES, not the unnormalized enrichment score. |
| `columns.pathway_col` | Exact header for the pathway name, for example `Term` or `Pathway`. These names appear in the pathway selector and table. |
| `columns.source_col` | Exact header for the pathway collection, for example `Source`. Each value names a gene-set library such as `MSigDB_Hallmark_2020`; these values populate the source selector. |
| `columns.leading_edge_col` | Exact header for the semicolon-separated leading-edge genes, for example `Lead_genes` or `leadingEdge`. |
| `adjp_cutoff` | Adjusted p-value threshold used to summarize enriched pathways, commonly `0.05`. |
| `nes_cutoff` | Positive NES magnitude threshold for the summaries, for example `1.5`. Up-enriched pathways must have NES greater than this value; down-enriched pathways must have NES less than its negative. |

The summary counts require **both** adjusted p-value below `adjp_cutoff` and
NES beyond the positive or negative `nes_cutoff`. These are strict
comparisons, not inclusive boundaries. The thresholds summarize supplied
results; they do not recalculate enrichment. Rerun preprocessing after changing
them.

All paths are resolved from the directory where you run the commands, not
from the configuration file's directory. Use absolute paths if that is easier.

### 4. Pathway membership and gene identifiers are downloaded for you

You do not supply a pathway-membership file. During preprocessing, ADEX:

1. Reads the distinct collection values in your `source_col` column and downloads each
   matching [Enrichr](https://maayanlab.cloud/Enrichr/) library through
   [GSEApy](https://gseapy.readthedocs.io/) for your `species`. The combined
   pathway-to-genes lookup is saved to `{outdir}/databases/gene-sets.json`.
2. Attaches each pathway's full gene membership to the results as a
   `Pathway Genes` column.
3. Builds a gene alias table from [MyGene.info](https://mygene.info/), saved
   to `{outdir}/databases/{species}-gene-aliases.parquet`, mapping gene
   symbols to Ensembl and Entrez IDs.

The library supplies the **full pathway membership**, while the leading-edge
column contains the subset contributing to enrichment in a particular
comparison. The dashboard lets users switch between these two gene sets.

Pathway members are gene symbols. If your differential results use Ensembl or
Entrez IDs instead, the app detects this and converts pathway members to IDs
with the alias table, so pathway genes still highlight on the differential
plots. When a symbol maps to several IDs, the first is used.

```{note}
Preprocessing needs internet access the first time. The gene alias table can take
a few minutes per species and is reused on later runs; delete it to rebuild.
Gene sets are also downloaded and cached locally.
```

A collection value that is not an Enrichr library for your species prints a
warning and is skipped.

### 5. Output files

Enrichment outputs are written under `adex.preprocess.outdir`, alongside the
differential outputs; see
[Project Configuration](../input_files/config.md#5-locations-of-processed-files)
for how that folder is chosen.

| File | Contents |
| --- | --- |
| `{outdir}/enrichment/results.parquet` | All processed pathway results, with comparison tags and full pathway membership. |
| `{outdir}/enrichment/meta.parquet` | Pathway names, collections, and full gene membership. |
| `{outdir}/enrichment/summaries.parquet` | Numbers of tested, up-enriched, and down-enriched pathways grouped by comparison covariates. |
| `{outdir}/databases/gene-sets.json` | Downloaded pathway-to-genes lookup. |
| `{outdir}/databases/{species}-gene-aliases.parquet` | Gene symbol to Ensembl and Entrez ID mapping. |

All pathway collections remain in **one results file**, with the source
selector filtering them in the app.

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
differential and enrichment steps; it is not a standalone enrichment analysis
command. Stop and resolve errors before launching the app.

Open **http://localhost:8050** and check:

1. The experimental dropdowns select the intended comparison.
2. The pathway source selector contains the collections in your `source_col` column.
3. Selecting a source shows its pathways in the enrichment plot and table.
4. Selecting a pathway highlights its leading-edge genes or full pathway members
   on the differential plots.

Leave the terminal running while exploring, and press **Ctrl+C** to stop the
server. Use a trusted environment: the app listens on all network interfaces
on port 8050 and does not provide authentication.

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| Enrichment preprocessing does not run | Put `enrichment` under `adex.preprocess`, alongside `differential`, and pass the edited configuration to the command. |
| A column cannot be found | Check TSV separators, the headers mapped under `columns`, and every covariate column. |
| The app does not start after adding enrichment | Check `analysis_type` is `gsea`, `ora`, or `go`, and that `experiment.species` is set. |
| A gene-set source is skipped with a warning | Use an Enrichr library name available for your species, such as `MSigDB_Hallmark_2020`. |
| Pathways have empty full membership | Match pathway names exactly to the Enrichr library's terms. |
| Preprocessing fails while downloading | Check internet access; gene sets and the gene alias table are downloaded on first use. |
| A comparison has no pathways | Check the covariate labels in both input files and whether null values caused rows to be dropped. |
| Pathway genes do not highlight on differential plots | Check the alias table exists under `{outdir}/databases/`; for symbol-based results, check symbols match those in the pathway library. |
| The app cannot find enrichment outputs | Use the same `adex.preprocess.outdir` for preprocessing and the app, and rerun `adex-preprocess`. |
