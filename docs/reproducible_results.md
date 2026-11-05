# Reproducible Results

The [adex-paper repository](https://github.com/aifimmunology/adex-paper) contains
the analysis workflow used to download example datasets and run the differential
tests demonstrated in the [gallery](gallery.md). Use this workflow to trace how
the example results were produced and reproduce the analyses before exploring
their outputs in ADEX.

## Example datasets and analyses

| Project | Data and experimental context | Differential programs |
| --- | --- | --- |
| airway | Bulk RNA-Seq of four human airway smooth muscle cell lines treated with dexamethasone. | DESeq2, edgeR, limma |
| Sound Life | Bulk RNA-Seq of human whole blood samples stimulated with LPS, PolyIC, SEB, and a control condition. | DESeq2, edgeR, limma |
| VRD | Single-cell chromatin accessibility profiling of human T-cell subtypes treated with Velcade, Revlimid, and Dexamethasone for 24 hours versus a DMSO control. | ArchR, SnapATAC2 |

Refer to the repository for the dataset download sources, preparation steps,
analysis settings, and workflow targets. These details define the inputs and
comparisons needed to reproduce each set of differential results.

## Snakemake workflow

The workflow is written in [Snakemake](https://snakemake.readthedocs.io/), which
organizes analysis steps as rules with explicit inputs and outputs. Snakemake
uses these dependencies to determine which steps must run and which completed
outputs can be reused.

The workflow should run across a variety of compute environments, from local
workstations to shared servers and compute clusters. Execution on a particular
system depends on the required software, available memory and CPU resources,
and any site-specific Snakemake executor or profile configuration. Portability
does not imply that every operating system or scheduler has been tested.
