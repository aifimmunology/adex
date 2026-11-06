# Airway: from RNA-seq counts to three differential expression dashboards

This tutorial walks through an analysis of the **airway** RNA-seq dataset with
**DESeq2, edgeR, and limma**, followed by interactive visualization in ADEX.
You do not need to write a statistical analysis from scratch: we will use the
scripts, experimental design, and example configurations in the
[ADEX paper repository](https://github.com/aifimmunology/adex-paper).

By the end, you will have:

- A downloaded count matrix and sample metadata.
- Differential expression results from all three methods.
- One ADEX configuration and visualization folder for each method.
- A running ADEX application that you can explore in a web browser.

The DESeq2 analysis in this workflow uses **PyDESeq2**, the Python implementation
of DESeq2, rather than the R package. The other analyses use R's edgeR
quasi-likelihood workflow and limma-voom.

## 1. Understand the experiment

The dataset contains eight samples: four human airway smooth muscle cell lines,
each measured with and without dexamethasone treatment. Cells were treated with
1 micromolar dexamethasone for 18 hours. See the
[original study](https://pubmed.ncbi.nlm.nih.gov/24926665/) and the
[Bioconductor airway package](https://bioconductor.org/packages/airway/) for
background.

The paper workflow uses the design:

```text
~dex + celltype
```

Here, `dex` distinguishes `treated` from `control`. Despite its name, `celltype`
identifies the **four cell lines**, not four different biological cell types.
Including it in the model accounts for baseline differences between cell lines
when testing treatment.

The airway rows in the paper repository's
[`config/analysis.csv`](https://github.com/aifimmunology/adex-paper/blob/development/config/analysis.csv)
specify seven comparisons:

| Variable tested (`contrast`) | First group (`group1`) | Reference group (`group2`) |
| --- | --- | --- |
| `dex` | `treated` | `control` |
| `celltype` | `N61311` | `N052611` |
| `celltype` | `N61311` | `N080611` |
| `celltype` | `N61311` | `N061011` |
| `celltype` | `N052611` | `N080611` |
| `celltype` | `N052611` | `N061011` |
| `celltype` | `N080611` | `N061011` |

A positive log2 fold change means higher expression in **group1 relative to
group2**. For the treatment comparison, a log2 fold change of 1 means approximately
twofold higher expression in treated samples.

The analysis scripts subset the samples to the two groups being compared and
fit the configured design. Treatment testing uses all eight samples; a
cell-line comparison uses the four samples from those two lines. All seven
comparisons are run separately by each method.

## 2. Prepare your software and working folder

Use a terminal on macOS or Linux. On Windows, use a Linux terminal through
[WSL](https://learn.microsoft.com/windows/wsl/install).

Install these tools before continuing:

- [Git](https://git-scm.com/downloads), to download the workflow.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), to run its Python
  tools and install ADEX.
- [Conda](https://docs.conda.io/projects/conda/en/latest/user-guide/install/index.html),
  to let the workflow create separate software environments for the analyses.
- `curl` and `gzip`, usually already available on macOS and Linux.

Check that your terminal can find them:

```bash
git --version
uv --version
conda --version
curl --version
gzip --version
```

If a command is not found, complete that tool's installation and open a new
terminal before proceeding. If a Conda environment is active, run
`conda deactivate` before continuing; repeat if another environment remains
active.

Download the workflow using HTTPS, which does not require setting up an SSH key:

```bash
git clone https://github.com/aifimmunology/adex-paper.git
cd adex-paper
git rev-parse HEAD
```

Save the printed revision with your analysis notes if you want to reproduce
exactly the same workflow later. **Run the following commands from this
directory unless a step explicitly tells you to change directories.**

Snakemake is the workflow manager: it runs the analysis scripts in dependency
order. `uv run` installs the workflow's Python dependencies on first use.
The workflow requires Python 3.13 or newer; its Conda environment files specify
the analysis software versions separately. You do not need to install R
packages manually.

## 3. Download the count matrix and metadata

These are the same public CSV files used by the paper workflow's `get_airway`
download rule. Download them explicitly so you can inspect the inputs before
running an analysis:

```bash
mkdir -p data/airway

curl --fail --location --retry 3 \
  --output data/airway/metadata.csv \
  https://raw.githubusercontent.com/BRITE-REU/programming-workshops/refs/heads/master/source/workshops/02_R/files/airway_metadata.csv

curl --fail --location --retry 3 \
  --output data/airway/counts.csv \
  https://raw.githubusercontent.com/BRITE-REU/programming-workshops/refs/heads/master/source/workshops/02_R/files/airway_scaledcounts.csv

gzip -c data/airway/counts.csv > data/airway/counts.csv.gz
gzip -t data/airway/counts.csv.gz
```

Stop if a download reports an error. The last command checks that the compressed
file is readable; it prints nothing on success. Keep the uncompressed copy if
you want to inspect it in a text editor.

These are **prepared gene-level counts**, not sequencing reads. The source
names the count file `airway_scaledcounts.csv`; this tutorial deliberately
uses the paper's input rather than substituting another airway quantification.
It does not cover alignment or read counting. For your own experiment, use
count inputs appropriate for the differential method, not TPM, FPKM, or
log-transformed expression.

Open the metadata in a text editor or spreadsheet. It should contain:

```text
id,dex,celltype,geo_id
SRR1039508,control,N61311,GSM1275862
SRR1039509,treated,N61311,GSM1275863
SRR1039512,control,N052611,GSM1275866
SRR1039513,treated,N052611,GSM1275867
SRR1039516,control,N080611,GSM1275870
SRR1039517,treated,N080611,GSM1275871
SRR1039520,control,N061011,GSM1275874
SRR1039521,treated,N061011,GSM1275875
```

The count matrix has genes in rows and these eight sample IDs as columns.
Sample IDs must match the metadata exactly. Keep the downloaded files unchanged
when reproducing this example.

## 4. Run all three differential expression methods

First, preview the work without running it:

```bash
uv run --python 3.13 snakemake --cores 4 --use-conda --dry-run \
  results/deseq2/airway/all-differential-results.csv.gz \
  results/edgeR/airway/all-differential-results.csv.gz \
  results/limma/airway/all-differential-results.csv.gz
```

The three paths are **requested output files**, not inputs you need to supply.
Snakemake works backward from them to determine which analyses to run.
Specifying these targets limits the run to airway: it does not download the
paper's other RNA-seq or scATAC-seq datasets.

If the preview succeeds, run the analysis:

```bash
uv run --python 3.13 snakemake --cores 4 --use-conda \
  results/deseq2/airway/all-differential-results.csv.gz \
  results/edgeR/airway/all-differential-results.csv.gz \
  results/limma/airway/all-differential-results.csv.gz
```

`--cores 4` allows up to four CPU cores; reduce it if necessary.
`--use-conda` creates and uses the environments described in the workflow.
The first run also downloads software, so allow extra time and disk space.
If environment creation fails, read the solver error: the pinned packages
must be available for your operating system and processor. Do not silently
substitute package versions if your goal is to reproduce the paper.

Each method runs seven comparisons, writes a differential result and an MA
plot PDF for each comparison, and then combines its result tables.
For example:

```text
results/deseq2/airway/
    treated-control-dex/
        differential.csv.gz
        plotMA.pdf
    ...six cell-line comparison folders...
    all-differential-results.csv.gz
```

The equivalent folders are created under `results/edgeR/airway` and
`results/limma/airway`. A combined table contains a gene identifier, statistical
results, and three labels: `group1`, `group2`, and `contrast`. These labels later
become ADEX dropdowns.

The methods do not use identical preprocessing or statistical tests:

| Method | Low-expression filtering in this workflow | Analysis |
| --- | --- | --- |
| PyDESeq2 | Retain genes with at least 10 counts summed over the selected samples | DESeq2 model and contrast testing |
| edgeR | Retain genes reaching at least 1 count per million in any selected sample | Library normalization and a quasi-likelihood test |
| limma | Same CPM filter and library normalization as the edgeR script | voom, linear modeling, and empirical Bayes moderation |

Consequently, do not expect identical tested gene sets, adjusted p-values,
or numbers of significant genes. This is a reproduction of the supplied
workflows, not a benchmark that holds every preprocessing choice constant.

## 5. Install ADEX in a separate environment

Keep the visualization software separate from the workflow's analysis
environments:

```bash
uv venv --python 3.13 .venv-adex
uv pip install --python .venv-adex/bin/python adex
source .venv-adex/bin/activate

adex-preprocess --version
adex-app --version
```

Record the ADEX version alongside the workflow revision. Keep this environment
active for the remaining steps. If you open a new terminal, return to your
`adex-paper` directory and run `source .venv-adex/bin/activate` again.

## 6. Prepare one ADEX configuration for each method

ADEX **visualizes existing statistical results**; it does not run DESeq2,
edgeR, or limma. Its JSON configuration tells it where the results are, which
columns to use, which comparisons to show, and where to read visualization
files.

The paper repository supplies one airway template for each method in
`config/adex-examples`. We will adapt those templates rather than ask you to
build three configurations by hand.

There are three important details:

1. The paper templates use the older top-level key `sc-deg-explorer`. The
   current ADEX entry points expect **`adex`**.
2. The nested `adex.preprocess.differential` and `adex.data.differential` keys
   are the same for all three methods. They identify differential-result
   configuration, not a statistical test; the column mapping fits each
   method's results.
3. `adex-preprocess` writes to the paths in `adex.data.differential.files`.
   This tutorial keeps **`.adex/deg` relative to each method's working
   directory** to avoid overwriting another method's visualization files.
   Relative paths are resolved from that working directory.

The statistical columns differ as follows:

| Method | Gene | Adjusted p-value | Log2 fold change | Expression summary |
| --- | --- | --- | --- | --- |
| PyDESeq2 | `gene` | `padj` | `log2FoldChange` | `baseMean` |
| edgeR | `gene` | `FDR` | `logFC` | `logCPM` |
| limma | `gene` | `adj.P.Val` | `logFC` | `AveExpr` |

**A note about the MA plot:** ADEX's current preprocessor log2-transforms the
configured mean-expression column. DESeq2's `baseMean` is on a linear scale,
but edgeR's `logCPM` and limma-voom's `AveExpr` are already log2-scale summaries.
The preparation script below adds a linear-scale column, `mean_expression =
2 ** expression_summary`, to copies of those two result tables. ADEX's log2
transformation then recovers the original summary. It does **not** change
fold changes, p-values, or the original result files. The MA plot's expression
axis remains method-specific; these summaries are not interchangeable measures
of absolute expression.

### Create the preparation script

In a text editor, create a file named `prepare_airway_adex.py` in the
`adex-paper` directory. Copy the following code into it and save the file.
You can run it unchanged.

```python
import csv
import gzip
import json
from pathlib import Path


methods = {
    "deseq2": ("padj", "log2FoldChange", "baseMean"),
    "edgeR": ("FDR", "logFC", "logCPM"),
    "limma": ("adj.P.Val", "logFC", "AveExpr"),
}

for method, (padj_col, lfc_col, expression_col) in methods.items():
    result_dir = Path("results") / method / "airway"
    app_dir = result_dir / "adex"
    app_dir.mkdir(exist_ok=True)

    template = Path("config/adex-examples") / f"{method}-airway-template.json"
    config = json.loads(template.read_text())
    settings = config.pop("sc-deg-explorer")
    config["adex"] = settings
    config["app"]["app_description"] = (
        f"Airway RNA-seq: treatment and cell-line comparisons using {method}."
    )
    config["app"]["modules"] = {
        "help_page_content": "assets/markdown/help_page.md",
        "startup_modal_content": "assets/markdown/startup_modal.md",
        "covariate_help": "assets/markdown/covariate-help.md",
        "gene_panel": True,
    }

    # Work on a copy; preserve the statistical analysis output.
    mean_col = expression_col if method == "deseq2" else "mean_expression"
    with gzip.open(result_dir / "all-differential-results.csv.gz", "rt") as source:
        reader = csv.DictReader(source)
        fields = list(reader.fieldnames)
        if method != "deseq2":
            fields.append(mean_col)
        first_gene = None
        with gzip.open(app_dir / "differential-for-adex.csv.gz", "wt") as target:
            writer = csv.DictWriter(target, fieldnames=fields)
            writer.writeheader()
            for row in reader:
                if first_gene is None:
                    first_gene = row["gene"]
                if method != "deseq2":
                    row[mean_col] = 2 ** float(row[expression_col])
                writer.writerow(row)
    if first_gene is None:
        raise ValueError(f"No differential results found for {method}")

    settings["experiment"] = {
        "covariates": ["group1", "group2", "contrast"],
        "default_features": {
            "group1": "treated",
            "group2": "control",
            "contrast": "dex",
        },
        "default_gene": first_gene,
    }
    settings["preprocess"]["differential"] = {
        "file": "differential-for-adex.csv.gz",
        "no-means": False,
        "adjp_cutoff": 0.05,
        "cell_type_annotation": {"file": ""},
        "columns": {
            "gene_col": "gene",
            "padj_col": padj_col,
            "lfc_col": lfc_col,
            "mean_col": mean_col,
        },
    }
    settings["data"]["differential"] = {
        "specifications": {
            "data_type": "deg",
            "file_type": "parquet",
            "ma_plot": True,
            "deg_by_covariates": True,
            "summaries_plot": {
                "make": False,
                "const_covariates": ["group1", "group2"],
                "vary_covariate": ["contrast"],
            },
        },
        "files": {
            "adjp": ".adex/deg/adjp.parquet",
            "log2fc": ".adex/deg/log2fc.parquet",
            "t_adjp": ".adex/deg/t-adjp.parquet",
            "t_log2fc": ".adex/deg/t-log2fc.parquet",
            "meta": ".adex/deg/meta.parquet",
            "means": ".adex/deg/means.parquet",
            "summaries": ".adex/deg/summaries.parquet",
        },
    }
    config_file = app_dir / "config.json"
    config_file.write_text(json.dumps(config, indent=4) + "\n")
    print(f"Prepared {config_file}")
```

Run it from the `adex-paper` directory with the ADEX environment active:

```bash
python prepare_airway_adex.py
```

It should print three `Prepared .../adex/config.json` messages. Each new `adex`
folder contains a prepared results copy and its configuration. Open one of the
JSON files in your editor to inspect it.

The configuration's key choices are:

- `covariates`: the result-table columns used to select a comparison.
- `default_features`: a valid starting combination, here treated versus control
  for `dex`. These are result labels, not a second statistical model.
- `default_gene`: an identifier present in the results. Airway uses Ensembl
  gene IDs; use those IDs when searching the dashboard.
- `columns`: the method-specific column mapping described above.
- `adjp_cutoff`: 0.05 for the precomputed differential-expression summaries.
- `summaries_plot.make`: `false`, because this tutorial does not supply the
  cell-type color annotation needed for that optional summary plot.
- `files`: the Parquet files that preprocessing will create and the app will read.

The script uses ADEX's packaged help text. You can later replace it with
study-specific Markdown files and update the paths under `app.modules`.

## 7. Check the statistical results

Before launching the application, check that each combined table has the seven
expected comparisons. Create a second file, `check_airway_results.py`, in the
`adex-paper` directory, copy in this code, and run it with
`python check_airway_results.py`:

```python
import csv
import gzip
from collections import Counter


with open("config/analysis.csv") as handle:
    expected = {
        (row["Group1"], row["Group2"], row["Contrast"])
        for row in csv.DictReader(handle)
        if row["Study"] == "airway"
    }

for method, padj_col in [("deseq2", "padj"), ("edgeR", "FDR"), ("limma", "adj.P.Val")]:
    comparisons = Counter()
    treatment_genes = set()
    significant = set()
    path = f"results/{method}/airway/all-differential-results.csv.gz"
    with gzip.open(path, "rt") as handle:
        for row in csv.DictReader(handle):
            comparison = (row["group1"], row["group2"], row["contrast"])
            comparisons[comparison] += 1
            if comparison == ("treated", "control", "dex"):
                treatment_genes.add(row["gene"])
                if row[padj_col] not in ("", "NA", "NaN", "nan"):
                    if float(row[padj_col]) < 0.05:
                        significant.add(row["gene"])
    if set(comparisons) != expected:
        raise ValueError(f"Unexpected or missing comparisons in {path}")
    print(
        f"{method}: {len(comparisons)} comparisons; "
        f"{len(treatment_genes)} genes in the treatment test; "
        f"{len(significant)} with adjusted p-value < 0.05"
    )
```

Each method should report **7 comparisons**. The gene counts need not match
between methods. Missing adjusted p-values are not counted as significant.
Keep this output as a record of your run; fixed significant-gene counts are
not a reliable installation check across software versions.

## 8. Preprocess and serve the DESeq2 application

Starting from the `adex-paper` directory, change into the DESeq2 visualization
folder:

```bash
cd results/deseq2/airway/adex
adex-preprocess --config config.json
ls .adex/deg
```

Preprocessing converts the labeled results into **Parquet**, a compact tabular
format used by ADEX. It does not repeat the statistical analysis. Confirm that
the output includes `adjp.parquet`, `log2fc.parquet`, `t-adjp.parquet`,
`t-log2fc.parquet`, `meta.parquet`, `means.parquet`, and `summaries.parquet`.
The preprocessor also writes `deg.parquet`.

Now start the application **from the same folder and with the same configuration**:

```bash
adex-app --config config.json
```

Open **http://localhost:8050** in your browser. Leave the terminal running while
using the application. Press **Ctrl+C** in that terminal to stop it.

The current entry point listens on `0.0.0.0:8050`, so it may also be reachable
from other machines depending on your firewall. Use a trusted workstation or
network; this command is a local exploration workflow, not an authenticated
public deployment.

### Explore and check the dashboard

1. Confirm that the title identifies the DESeq2 airway analysis.
2. Confirm the starting dropdowns are `treated`, `control`, and `dex`.
3. Inspect the volcano plot and result table. Positive log2 fold changes are
   higher in treated samples; negative changes are lower.
4. Set the adjusted p-value threshold to 0.05. If comparing with the count
   printed in step 7, remove any additional fold-change filter and check the
   treatment table rather than counting plotted points by eye.
5. Inspect the MA plot. Its horizontal axis is log2 mean expression for this
   method, not a per-sample expression measurement.
6. Select a gene using its Ensembl ID and explore the available comparisons.
   When switching to a cell-line comparison, set **all three dropdowns** to
   a combination in the table in step 1. Arbitrary combinations, such as a
   cell-line ID with `contrast = dex`, do not correspond to a computed test.

## 9. Repeat for edgeR and limma

Only one of these applications can use port 8050 at a time. Stop the previous
server with **Ctrl+C** before starting the next one.

From the DESeq2 `adex` folder, return to the workflow root and launch edgeR:

```bash
cd ../../../..
cd results/edgeR/airway/adex
adex-preprocess --config config.json
adex-app --config config.json
```

Open or refresh **http://localhost:8050**. Confirm that the title now identifies
edgeR, then repeat the treatment comparison checks. Its adjusted p-values come
from `FDR`, its fold changes from `logFC`, and its MA expression axis recovers
the original `logCPM` values.

Stop that server, then launch limma:

```bash
cd ../../../..
cd results/limma/airway/adex
adex-preprocess --config config.json
adex-app --config config.json
```

The limma dashboard uses `adj.P.Val`, `logFC`, and an MA expression axis that
recovers `AveExpr`. Compare the direction and magnitude of treatment effects,
as well as adjusted p-values, for the same gene across the three dashboards.
Disagreement close to a significance cutoff is not by itself evidence that
one analysis failed.

You now have three independent result/configuration pairs. To reopen any one,
activate the ADEX environment, change into that method's `adex` folder, and run
`adex-app --config config.json`. Rerun preprocessing if you change the input
results, column mappings, covariates, or preprocessing settings.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `uv`, `conda`, or another command is not found | Finish installation and reopen the terminal. For ADEX commands, activate `.venv-adex` from the workflow root. |
| Snakemake tries to run other datasets | Include all three explicit airway targets from step 4; do not run the default workflow target. |
| An analysis fails | Read the terminal error and the corresponding log under `logs/deseq2/airway`, `logs/edgeR/airway`, or `logs/limma/airway`. Resolve the error before continuing. |
| `KeyError: 'adex'` | An old paper template was passed directly to a current ADEX entry point. Run the preparation script and use its generated configuration. |
| Input or Parquet file is missing | Run both ADEX commands from the method's `adex` folder, not the workflow root. Preprocessing must finish successfully before app startup. |
| A configured column cannot be found | Check the method's column mapping and use the prepared results copy, which includes `mean_expression` for edgeR and limma. |
| The wrong method appears or results seem overwritten | Keep separate `adex` working folders and check the configuration's input and output paths. The configurations in this tutorial write to the current folder's `.adex/deg`. |
| The app reports an unavailable comparison | Select a valid `group1`, `group2`, and `contrast` combination from step 1. |
| Port 8050 is already in use | Stop your previous ADEX server with Ctrl+C. |
| A help page, external style, or gene annotation does not load | Some resources require internet access. Check connectivity; optional gene annotation is separate from the local differential results. |

For more on adapting this example to your own data, see
[Configuration](../input_files/config.md) and [Input Data Format](../data_input_format.md).
