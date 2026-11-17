# Overview

![](_static/myeloma-bone-deseq2.png)

[![PyPI version](https://img.shields.io/pypi/v/ADEX)](https://pypi.org/project/ADEX/)
[![Documentation build](https://img.shields.io/github/actions/workflow/status/aifimmunology/adex/docs.yml?branch=development&label=Documentation)](https://github.com/aifimmunology/adex/actions/workflows/docs.yml)
[![License](https://img.shields.io/badge/License-Allen%20Institute%20Software%20License-blue)](https://github.com/aifimmunology/adex/blob/HEAD/LICENSE)
[![Maintainer](https://img.shields.io/badge/Maintainer-gartician-blue)](https://github.com/gartician)

ADEX allows life scientists to interactively and efficiently explore large volumes of differential features (genes, peaks, etc.) with minimal coding experience. Given the results of one or (more often) several differential tests and a configuration file, ADEX enable users to:

- **Explore DEGs** through interactive volcano plots, MA plots, and per-covariate DEG views.
- **Investigate gene expression** for any selected gene using pseudo-bulk box plots stratified by donor, condition, or cell type.
- **Analyze pathway enrichment** results (GSEA or ORA) via volcano plots and pathway selection dropdowns.
- **Filter by cell type and experimental covariates** (e.g., day, treatment, cytokine) using sidebar dropdowns that dynamically update all plots.
- **Browse gene panels** to quickly navigate to genes of interest.

ADEX was built upon [Python](https://www.python.org/) and [Dash](https://dash.plotly.com/), and installation is conveniently facilitated by tools like [pip](https://pypi.org/project/pip/) and [uv](https://docs.astral.sh/uv/). The package itself is hosted by [PyPI](https://pypi.org/project/ADEX). A complete documentation site with examples and user guide is available here: https://www.google.com

# Citation

If you use our program to visualize your data, please cite the following paper:

```
Link to paper.
```

```{toctree}
:maxdepth: 1
:caption: Getting Started
:hidden:

installation
quick_start
gallery
```

```{toctree}
:maxdepth: 2
:caption: Configuration
:hidden:

input_files/config
data_input_format
```

```{toctree}
:maxdepth: 2
:caption: Tutorials
:hidden:

tutorials
```

```{toctree}
:maxdepth: 2
:caption: Miscellaneous
:hidden:

developers_guide
reproducible_results
faq
```
