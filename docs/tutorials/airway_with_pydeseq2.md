# Airway: download RNA-seq data and run PyDESeq2

This tutorial takes you from downloading an example RNA-seq dataset to saving
a table of differentially expressed genes using **PyDESeq2**, the Python
implementation of DESeq2. No previous Python experience is required.

You will use a Jupyter notebook: a document in your web browser where you run
small pieces of Python code and see their output immediately below them.
You do not need R, Snakemake, ADEX, or a copy of the paper repository.

By the end, you will have:

- The airway gene count matrix and sample information on your computer.
- A treatment-versus-control analysis that accounts for the paired cell lines.
- Six pairwise cell-line comparisons that account for treatment.
- A combined CSV table of all seven comparisons, ready to bring into one ADEX
  app.

The download sources, statistical design, and low-count filter follow the
[ADEX paper workflow](https://github.com/aifimmunology/adex-paper):
its `get_airway` download rule, `config/analysis.csv`, and
`src/differential/run_pydeseq2.py`. Here we fit one model to all eight samples
and reuse it for all seven comparisons directly in Python. Unlike the paper's
script, we do not subset samples and refit the model for each cell-line pair,
so those results need not match the workflow's pairwise fits.

## 1. Understand the experiment

The **airway** dataset contains eight RNA-seq samples from four human airway
smooth muscle cell lines. Each cell line was measured twice: once without
treatment and once after treatment with 1 micromolar dexamethasone for 18 hours.
See the [original study](https://pubmed.ncbi.nlm.nih.gov/24926665/) and the
[Bioconductor airway package](https://bioconductor.org/packages/airway/) for
background.

We will explore two kinds of biological questions with the same model:

1. **Which genes change expression after dexamethasone treatment, accounting
   for differences between the four cell lines?**
2. **Which genes differ between pairs of cell lines, accounting for
   dexamethasone treatment?**

The second question compares these particular cell lines, not different
biological cell types or populations of donors.

We need two files:

| File | What it contains |
| --- | --- |
| Count matrix | Genes in rows, samples in columns, and a count for each gene in each sample |
| Metadata | One row per sample, identifying its treatment and cell line |

These are already prepared gene-level counts, not raw sequencing reads. The
source file is named `airway_scaledcounts.csv`; we use the same file as the
paper workflow rather than substituting another airway quantification.
For your own experiment, use non-negative integer counts appropriate for
DESeq2, **not TPM, FPKM, normalized counts, or log-transformed expression**.
This tutorial does not cover alignment or read counting.

## 2. Install Python and open a notebook

If you do not already have Conda, install
[Miniforge](https://conda-forge.org/download/), choosing the installer for your
operating system and processor. Conda lets you keep the software for this
tutorial separate from other software on your computer.

Open **Terminal** on macOS or Linux, or the **Miniforge Prompt** on Windows.
The commands in this section belong in that terminal, not in Python.
Run each line and wait for it to finish before entering the next:

```bash
conda create --name airway python=3.12 pip --yes
conda activate airway
python -m pip install "pydeseq2==0.5.4" jupyterlab
mkdir airway-tutorial
cd airway-tutorial
python -m jupyterlab
```

The installation requires internet access and may take several minutes.
If any command reports an error, resolve it before continuing. If `conda`
is not recognized, reopen the terminal recommended by your Conda installer.

The last command starts JupyterLab and usually opens it in your browser.
If it does not, copy the local URL printed in your terminal into your browser.
Keep that terminal open while you work.

In JupyterLab:

1. Under **Notebook**, click **Python 3 (ipykernel)**.
2. Rename the notebook to `airway-pydeseq2.ipynb` by right-clicking its tab
   and choosing **Rename Notebook**.
3. Copy the first Python block below into the empty cell.
4. Press **Shift+Enter** to run it and move to the next cell.
5. Repeat for each subsequent Python block, in order.

**All remaining code blocks are Python and belong in notebook cells.**
Do not copy the triple backticks around a block. While a cell is running,
its execution indicator shows `[*]`; wait for a number to appear before
continuing. If a red error message appears, stop at that cell rather than
running later steps.

## 3. Set up your analysis folder

Run this in your first notebook cell:

```python
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd
from pydeseq2.dds import DeseqDataSet
from pydeseq2.default_inference import DefaultInference
from pydeseq2.ds import DeseqStats

data_dir = Path("data") / "airway"
results_dir = Path("results") / "deseq2" / "airway"
data_dir.mkdir(parents=True, exist_ok=True)
results_dir.mkdir(parents=True, exist_ok=True)

print("Working folder:", Path.cwd())
```

`import` makes a package's tools available in your notebook. `Path` describes
a location on your computer. The code creates folders inside your working
folder for the downloaded data and aggregated results.

Check that the printed working folder is your `airway-tutorial` folder.
If you see `ModuleNotFoundError`, check that you started JupyterLab after
activating the `airway` environment in step 2.

## 4. Download the count matrix and sample metadata

Run this cell while connected to the internet:

```python
source = (
    "https://raw.githubusercontent.com/BRITE-REU/programming-workshops/"
    "refs/heads/master/source/workshops/02_R/files"
)

urlretrieve(f"{source}/airway_metadata.csv", data_dir / "metadata.csv")
urlretrieve(f"{source}/airway_scaledcounts.csv", data_dir / "counts.csv")

print("Downloaded:", (data_dir / "metadata.csv").resolve())
print("Downloaded:", (data_dir / "counts.csv").resolve())
```

These are the public files used by the paper workflow. Downloading them does
not require an account. If this cell reports a network or HTTP error, check
your connection and rerun it; do not continue with incomplete files.

Load the files and inspect the sample information:

```python
metadata = pd.read_csv(data_dir / "metadata.csv", index_col=0)
counts = pd.read_csv(data_dir / "counts.csv", index_col=0).transpose()

print("Sample information:")
print(metadata.to_string())
print("\nCount matrix (samples, genes):", counts.shape)
print("\nFirst five genes:")
print(counts.iloc[:, :5].to_string())
```

`index_col=0` tells Python to use the first column as row labels, rather than
measurements. `.transpose()` turns the original gene-by-sample matrix around:
**PyDESeq2 expects samples in rows and genes in columns**.
For these files, the printed count-matrix shape should be `(8, 38694)`.

The metadata should contain these eight samples:

| Sample ID | Treatment (`dex`) | Cell line (`celltype`) |
| --- | --- | --- |
| SRR1039508 | control | N61311 |
| SRR1039509 | treated | N61311 |
| SRR1039512 | control | N052611 |
| SRR1039513 | treated | N052611 |
| SRR1039516 | control | N080611 |
| SRR1039517 | treated | N080611 |
| SRR1039520 | control | N061011 |
| SRR1039521 | treated | N061011 |

Despite its name, `celltype` identifies the **cell line**, not different
biological cell types. The other metadata column, `geo_id`, is a public
repository identifier and is not used in the statistical model.

## 5. Check the inputs and remove very low-count genes

The sample labels must match between the files. This cell checks that they
match, puts them in the same order, and checks the count values:

```python
assert metadata.index.is_unique, "Duplicate sample IDs in metadata."
assert counts.index.is_unique, "Duplicate sample IDs in the count matrix."
assert counts.columns.is_unique, "Duplicate gene IDs in the count matrix."
assert set(counts.index) == set(metadata.index), "Sample IDs do not match."
assert len(metadata) == 8, "Expected eight airway samples."
assert set(metadata["dex"]) == {"treated", "control"}, "Unexpected treatments."
assert metadata[["dex", "celltype"]].notna().all().all(), "Missing sample labels."
assert metadata.groupby(["celltype", "dex"]).size().unstack().eq(1).all().all(), (
    "Expected one treated and one control sample for each cell line."
)

counts = counts.loc[metadata.index]
values = counts.to_numpy()
assert np.isfinite(values).all(), "Counts contain missing or non-finite values."
assert (values >= 0).all(), "Counts contain negative values."
assert (values == np.floor(values)).all(), "Counts are not whole numbers."

counts = counts.astype("int64")
print("Checks passed: eight paired samples with non-negative integer counts.")
```

An `assert` stops the analysis if an expected condition is not met. If one
fails, check that you downloaded the correct files and ran the earlier cells
in order. Do not remove the check or round inappropriate data to bypass it.

Now keep genes with **at least 10 counts summed across all eight samples**,
matching the paper's PyDESeq2 script:

```python
genes_before = counts.shape[1]
counts = counts.loc[:, counts.sum(axis=0) >= 10]
assert counts.shape[1] > 0, "No genes remain after filtering."

print("Genes before filtering:", genes_before)
print("Genes retained for analysis:", counts.shape[1])
```

This is a low-expression filter, not a significance threshold. It does not
require 10 counts in every sample. Do not normalize or log-transform these
counts before passing them to PyDESeq2; it estimates size factors internally.
With the supplied files, this filter retains **19,271 genes**.

## 6. Fit the differential expression model

Use the same design as the paper workflow:

```python
inference = DefaultInference(n_cpus=1)

dds = DeseqDataSet(
    counts=counts,
    metadata=metadata,
    design="~dex + celltype",
    refit_cooks=True,
    inference=inference,
)

dds.deseq2()
```

The design `~dex + celltype` asks the model to account for both treatment and
cell-line differences. This respects the paired experiment: each cell line
has a treated and an untreated sample.

`n_cpus=1` uses one processor core, which keeps this small example suitable
for a laptop. `refit_cooks=True` enables PyDESeq2's standard outlier-refitting
behavior where the data support it.

This cell fits the model and may take a few minutes. Messages about size
factors, dispersions, fold changes, and Cook's distances are normal progress
messages. Wait until the cell finishes.

With this small paired dataset, PyDESeq2 0.5.4 also warns that the residual
degrees of freedom are less than 3 and the dispersion prior may be poorly
estimated. This is a statistical warning, not a failed installation: the
analysis can finish, but the warning highlights uncertainty in estimating
variability from a small experiment. Keep it with your analysis notes.

## 7. Test treatment and cell-line differences using one fitted model

Fitting the model and choosing the comparison are separate steps. We can
reuse `dds` without fitting it again: first test **treated relative to
control**, then test all six pairs of cell lines while adjusting for treatment.

These cell-line comparisons are valid contrasts of the additive model
`~dex + celltype`. This model assumes the treatment effect is the same across
cell lines. They are **not** tests restricted to dexamethasone-treated samples,
and they do not test whether treatment responses differ between lines. That
would require an interaction model and sufficient replication; with only
one sample per treatment per line, a full interaction model would leave no
residual degrees of freedom.

Run this cell. Keep the indented lines indented: they are the instructions
that Python repeats for every comparison. The highlighted lines are the key
step for preparing results for ADEX: **tag each results dataframe with columns
describing its covariates before combining the tables**.

```{code-block} python
:emphasize-lines: 24-27

comparisons = [
    ("dex", "treated", "control"),
    ("celltype", "N61311", "N052611"),
    ("celltype", "N61311", "N080611"),
    ("celltype", "N61311", "N061011"),
    ("celltype", "N052611", "N080611"),
    ("celltype", "N052611", "N061011"),
    ("celltype", "N080611", "N061011"),
]

result_tables = []
for contrast, group1, group2 in comparisons:
    stats = DeseqStats(
        dds,
        contrast=[contrast, group1, group2],
        alpha=0.05,
        inference=inference,
    )
    stats.summary()

    results = stats.results_df.copy()
    results.index.name = "gene"

    # Tag the results so ADEX can distinguish the biological questions.
    results["contrast"] = contrast
    results["group1"] = group1
    results["group2"] = group2
    result_tables.append(results)

all_results = pd.concat(result_tables)
print("\nRows per comparison:")
print(all_results.groupby(["contrast", "group1", "group2"]).size().to_string())
```

`comparisons` lists the variable to test, the first group, and the reference
group for each test. The `for` loop runs these tests one at a time using the
same fitted `dds`. `.copy()` makes a separate results dataframe for each
comparison, and `.append()` collects it in the list `result_tables`.

**Tagging the results is that simple:** `results["contrast"] = contrast` adds
a column identifying which question was tested (`dex` or `celltype`).
`group1` and `group2` identify the groups. Together, these three columns let
ADEX distinguish the comparisons in one app; combining tables does not
require combining the statistical models or rerunning the analysis in ADEX.

**Using another differential expression program?** The same tagging step
applies. Start with that program's results dataframe, add columns describing
the comparison or other experimental covariates, collect the tagged tables,
and concatenate them. The tags can describe your own study, such as tissue,
time point, or treatment; they are not specific to PyDESeq2. Keep the gene
identifiers and statistical columns, and map that program's column names for
adjusted p-values, log2 fold changes, and mean expression in your ADEX
configuration. App configuration and visualization are outside this
tutorial's scope.

Finally, `pd.concat(result_tables)` stacks the seven dataframes into
`all_results`. Each gene now has one row per comparison, so repeated gene
IDs are expected. The printed summary should show **seven comparisons with
19,271 rows each**, or **134,897 rows** in total for the supplied data.

Important result columns are:

| Column | Meaning |
| --- | --- |
| `gene` (row label) | Ensembl gene identifier |
| `baseMean` | Mean normalized count across samples |
| `log2FoldChange` | Estimated expression change in `group1` relative to `group2` |
| `lfcSE` | Standard error of the log2 fold change |
| `stat` | Wald test statistic |
| `pvalue` | Unadjusted p-value |
| `padj` | Multiple-testing-adjusted p-value (Benjamini-Hochberg) |

A **positive** log2 fold change means higher expression in `group1`;
a **negative** value means lower expression in `group1` relative to `group2`.
For `dex`, this means treated relative to control. For `celltype`, it means
the first cell line relative to the second. A value of 1 corresponds to
approximately twice the expression, and -1 to approximately half.

Some p-values or adjusted p-values can be missing (`NaN`), for example because
of outlier handling or independent filtering. Missing does not mean zero,
and those genes should not be counted as significant.

This example reports the model's unshrunk fold changes, matching the paper's
script; it does not add a separate fold-change shrinkage step.

## 8. Export the aggregated results for ADEX

Run this cell to write the concatenated dataframe to one compressed CSV file.
Keep all tested genes, including those with non-significant or missing adjusted
p-values, so ADEX can display and filter the full results:

```python
output_file = results_dir / "all-differential-results.csv.gz"
all_results.to_csv(output_file)

print("Total gene-comparison rows:", len(all_results))
print("Unique genes tested:", all_results.index.nunique())
print("ADEX input file:", output_file.resolve())
```

Each adjusted p-value is calculated **within its own comparison**, not across
all seven comparisons together. Concatenating the tables does not recalculate
p-values or provide a single false-discovery-rate correction across the
combined app.

Your working folder now contains:

```text
airway-tutorial/
    airway-pydeseq2.ipynb
    data/
        airway/
            metadata.csv
            counts.csv
    results/
        deseq2/
            airway/
                all-differential-results.csv.gz
```

`all-differential-results.csv.gz` is the aggregated input file for ADEX,
compressed to save space. It contains the statistical results and the
`contrast`, `group1`, and `group2` tags for all seven comparisons. The gene
index is saved as the `gene` column. Keep this file, the downloaded inputs,
and your notebook.

Save your notebook with **Ctrl+S** (or **Command+S** on macOS).
You have now obtained differential expression results directly in Python:
there is no workflow manager or visualization application to run.

## 9. Stop and return to the analysis later

To stop JupyterLab, use **File > Shut Down** and confirm. To return another
day, open your terminal, navigate back to your `airway-tutorial` folder,
activate the `airway` environment, and run `python -m jupyterlab` again.
Open your saved notebook from the file browser.

A reopened notebook may show old output even though its Python session has
no variables loaded. To rerun the analysis, use **Kernel > Restart Kernel and
Run All Cells**; this downloads the inputs again and overwrites the result
files. Alternatively, to inspect the saved results without repeating the
analysis, run this in a fresh notebook in the same working folder:

```python
import pandas as pd

saved_results = pd.read_csv(
    "results/deseq2/airway/all-differential-results.csv.gz",
    index_col="gene",
)
treatment_results = saved_results.loc[saved_results["contrast"] == "dex"]
print(treatment_results.head(10).to_string())
```
