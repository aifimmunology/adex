# Frequently Asked Questions

## Why does preprocessing fail with "aggregation 'item' expected no or a single value"?

DESeq2 preprocessing may fail while writing `adjp.parquet` with an error like this (personal paths and internal traceback frames omitted):

```text
Writing to results/deg/adjp.parquet
  File "src/preprocessors/deseq2.py", in run
    df.pivot(on="barcodes", index=gene_col, values=padj_col).write_parquet(parquet_adjp)
polars.exceptions.ComputeError: aggregation 'item' expected no or a single value, got 3 values

This error occurred in the following expression:
        col("padj").filter([(col("barcodes")) ==v ("PolyIC||Null||geo.stimulation")]).item(allow_empty=true)
```

ADEX joins the configured covariate values to form a unique barcode, which becomes a column name in the output matrices. Each gene must have only one result per barcode. This error means multiple rows for the same gene share a barcode, so the pivot cannot select a single adjusted p-value.

The configured covariates may not distinguish all comparisons in your input data. Add another distinguishing column (for example, cell type, tissue, or time point) to `adex.experiment.covariates` in your project configuration. The column must exist in the input differential-results table, and its values must distinguish the otherwise overlapping results. Update `adex.experiment.default_features` with a valid default for the added covariate, then rerun preprocessing.

If the rows are genuinely duplicated rather than separate comparisons, correct the duplicates in the input table instead. Before rerunning, confirm that each combination of gene and covariate values occurs only once.
