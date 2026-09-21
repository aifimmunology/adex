# Data Input Format

ADEX expects tabular input with clear sample and group annotations.

## Required structure

Your input data should include:

- a gene identifier column
- a sample identifier column
- one or more expression values per sample
- metadata columns describing conditions or covariates

## Common format

```text
gene_id  sample_1  sample_2  sample_3  condition
GeneA    12.3      15.0      14.2      control
GeneB    9.8       8.4       10.1      treatment
```

## Metadata expectations

Metadata should be consistent and should match sample names in the expression table. Avoid missing or mismatched identifiers.

## Recommended practices

- Use one row per gene.
- Use consistent sample naming.
- Store grouping variables as explicit columns.
- Keep column names clean and machine-readable.
