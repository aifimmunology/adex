# ADEX: Allen Differential Expression eXplorer

## Overview

ADEX provides a guided interface for exploring differential expression results and related biological summaries. ADEX will work with differential feature programs (DESeq2, limma, edgeR, MAST, etc.) that generate pvalues and effect sizes, any sequencing platform (), and accommodate any experimental design (drug perturbation, longitudinal, retroactive, etc.).

Unlike other data visualization programs, the input data is CSVs with every feature labeled with any covariates. A covariate is typically considered the independent variables in your experiment. Advanced use cases can introduce analysis covariates to quickly see the effect of e.g. inclusion or exclusion of a DESeq2 factor.

## Citation

If you use our program to visualize your data, please cite the following paper:

```
Link to paper.
```

## Table of Content
```{toctree}
:maxdepth: 2

gallery
tutorials
configuration
data_input_format
developers_guide
faq
```
