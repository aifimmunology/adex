# Differential Results

## Prepare your differential-results file

ADEX displays differential results that you have already calculated; it does
not run differential tests. To get started, add covariate columns to the
original output from each differential test. 

```{tip}
ADEX uses covariate columns like tags to parse, organize, and display the results. Because
the tags describe the results rather than the software that produced them,
this approach makes ADEX agnostic to the differential program used.
You can even include results from multiple programs in one app to compare
their gene-expression results: add a `Method` covariate column and tag each
row with the program used, such as `DESeq2` or `limma`.
```

After adding the appropriate covariate values to every row in each test's
results file, aggregate the rows from all tests into **one comma-separated
file**, saved as `.csv` or `.csv.gz`. Each row should represent one tested
feature in one comparison. Do not combine the files before tagging them:
each test's rows need the covariate values that identify that test.

The combined file must include:

- A feature or gene identifier column.
- Adjusted p-value and log fold change columns, plus an optional mean-expression column (required only for the MA plot).
- One column for each covariate listed in `adex.experiment.covariates`.

The following example is from a perturbation experiment where whole-blood
samples were treated with LPS, PolyIC, SEB, and control treatment, followed by
RNA-Seq and differential analysis with DESeq2. The covariate columns tag the
comparison for each result
([complete example file](https://github.com/aifimmunology/adex/blob/development/assets/data/deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz)); bolded columns represent covariate columns.

| gene | baseMean | log2FoldChange | padj | **contrast** | **group1** | **group2** |
|---|---:|---:|---:|---|---|---|
| TSPAN6 | 8.336 | -0.155 | 0.477 | **geo.stimulation** | **LPS** | **Null** |
| DPM1 | 173.349 | 0.065 | 0.0447 | **geo.stimulation** | **LPS** | **Null** |
| SCYL3 | 85.631 | 0.308 | 3.72e-12 | **geo.stimulation** | **PolyIC** | **Null** |
| C1orf112 | 13.995 | -0.071 | 0.593 | **geo.stimulation** | **PolyIC** | **Null** |
| FGR | 3168.258 | 1.545 | 1.03e-265 | **geo.stimulation** | **PolyIC** | **Null** |

## Configure the input columns

Start with a copy of
[`config/template.json`](https://github.com/aifimmunology/adex/blob/development/config/template.json).
In `adex.experiment`, set `species` and list the covariate column names in
`covariates`. Every name must exactly match a header in the combined file. Set
`default_features` to values present in those columns, and `default_gene` to
a gene or feature in your data. See
[Project Configuration](../input_files/config.md) for every setting.

Under `adex.preprocess.differential`, set `file` to the combined results file
and map ADEX's column settings to the exact headers in your file. For the
example above:

```json
"differential": {
  "file": "data/differential-results.csv.gz",
  "columns": {
    "gene_col": "gene",
    "padj_col": "padj",
    "lfc_col": "log2FoldChange",
    "mean_col": "baseMean"
  }
}
```

The keys on the left are ADEX settings; the values on the right must match
the corresponding input-file headers, including capitalization. Covariates
are configured separately in `adex.experiment`, for example:

```json
"experiment": {
  "species": "human",
  "covariates": ["group1", "group2", "contrast"],
  "default_features": {
    "group1": "LPS",
    "group2": "Null",
    "contrast": "geo.stimulation"
  },
  "default_gene": "TSPAN6"
}
```

Covariate order matters: the first covariate is the right-hand group in a
volcano plot and the second is the left-hand group. Include any other
variables after those. Use consistent covariate names and values across the
results you want to explore together.
