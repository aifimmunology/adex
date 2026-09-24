# Overview

ADEX provides a guided interface for exploring differential expression results and related biological summaries. ADEX will work with differential feature programs (DESeq2, limma, edgeR, MAST, etc.) that generate pvalues and effect sizes and accommodate any experimental design (drug perturbation, longitudinal, retroactive, etc.).

A defining feature for ADEX is the flexible input data format. Given a differential results matrix of e.g. genes x [pval, effect size, mean expression], users should label every feature with experimental covariates. Several related files can be collected into a csv.gz file. 

A covariate is typically considered the independent variables in your experiment. Advanced use cases can introduce analysis covariates to quickly see the effect of e.g. inclusion or exclusion of a DESeq2 factor.

# Citation

If you use our program to visualize your data, please cite the following paper:

```
Link to paper.
```

# Table of Content
```{toctree}
:maxdepth: 2
:caption: Getting Started

installation
quick_start
```

```{toctree}
:maxdepth: 2
:caption: Configuration

data_input_format
input_files
```

```{toctree}
:maxdepth: 2
:caption: Tutorials

tutorials
```

```{toctree}
:maxdepth: 2
:caption: Miscellaneous

gallery
developers_guide
faq
```
