# Gallery

## Analyses on example datasets

ADEX was applied across a variety of projects and differential analysis methods. The results of each test can be reproduced using the [adex-paper](https://github.com/aifimmunology/adex-paper) repository. Select a card to open the interactive app, and additional information per project can be found here:

### Projects
* **airway:** Bulk RNA-Seq of four human airway smooth muscle cell lines treated
  with dexamethasone, with differential results from DESeq2, limma, and edgeR.
* **Sound Life:** Bulk RNA-Seq of human whole blood samples stimulated with LPS,
  PolyIC, SEB, and a control condition, analyzed using DESeq2, limma, and edgeR.
* **VRD:** Single-cell chromatin accessibility profiling of human T-cell subtypes
  treated with Velcade, Revlimid, and Dexamethasone for 24 hours versus a DMSO
  control, with differential results from ArchR and SnapATAC2.

### Differential programs

#### RNA-Seq
* **DESeq2:** Identifies differentially expressed genes from RNA-Seq counts using
  negative binomial models, with shrinkage estimates to improve stability.

* **edgeR:** Tests for differential expression in count data using negative
  binomial models and empirical Bayes methods to estimate variability.

* **limma:** Uses linear models and empirical Bayes moderation to test for
  differential expression; its voom workflow accounts for the mean-variance
  relationship in RNA-Seq data.

#### ATAC-Seq
* **ArchR:** A single-cell ATAC-Seq analysis toolkit that identifies differentially
  accessible regions and marker peaks across cell groups, with options to
  account for technical biases.

* **SnapATAC2:** A single-cell epigenomics analysis toolkit that supports
  differential accessibility testing to identify genomic regions that vary
  between cell groups.

::::{grid} 1 1 2 3
:gutter: 3

:::{grid-item-card}
:img-top: _static/airway-deseq2.png
:img-alt: ADEX interface showing airway DESeq2 results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/799cf0dd-b5dc-4047-afea-c7f82215800c//" target="_blank" rel="noopener noreferrer" aria-label="Explore airway DESeq2 results (opens in a new tab)"></a>

{bdg-secondary}`airway` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Four human airway smooth muscle cell lines treated with dexamethasone.

:::

:::{grid-item-card}
:img-top: _static/airway-limma.png
:img-alt: ADEX interface showing airway limma results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/bfcdc343-affb-4e06-aad2-1d584b480fa3//" target="_blank" rel="noopener noreferrer" aria-label="Explore airway limma results (opens in a new tab)"></a>

{bdg-secondary}`airway` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-limma">limma</span>

Four human airway smooth muscle cell lines treated with dexamethasone.

:::

:::{grid-item-card}
:img-top: _static/airway-edgeR.png
:img-alt: ADEX interface showing airway edgeR results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/5940d486-8758-4b01-a33a-8a516955c0aa//" target="_blank" rel="noopener noreferrer" aria-label="Explore airway edgeR results (opens in a new tab)"></a>

{bdg-secondary}`airway` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-edger">edgeR</span>

Four human airway smooth muscle cell lines treated with dexamethasone.

:::

:::{grid-item-card}
:img-top: _static/sound-life-deseq2.png
:img-alt: ADEX interface showing Sound Life DESeq2 results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/d336bd8b-c3fb-4d2e-ba82-2c06a360c8e3//" target="_blank" rel="noopener noreferrer" aria-label="Explore Sound Life DESeq2 results (opens in a new tab)"></a>

{bdg-secondary}`Sound Life` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Human whole blood samples stimulated with LPS, PolyIC, SEB, and control,
followed by RNA-Seq.

:::

:::{grid-item-card}
:img-top: _static/sound-life-limma.png
:img-alt: ADEX interface showing Sound Life limma results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/663db676-5311-4178-830b-e09a526badb8//" target="_blank" rel="noopener noreferrer" aria-label="Explore Sound Life limma results (opens in a new tab)"></a>

{bdg-secondary}`Sound Life` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-limma">limma</span>

Human whole blood samples stimulated with LPS, PolyIC, SEB, and control,
followed by RNA-Seq.

:::

:::{grid-item-card}
:img-top: _static/sound-life-edgeR.png
:img-alt: ADEX interface showing Sound Life edgeR results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/5d632294-0682-4dc4-8221-a6b5436a50ea//" target="_blank" rel="noopener noreferrer" aria-label="Explore Sound Life edgeR results (opens in a new tab)"></a>

{bdg-secondary}`Sound Life` {bdg-danger}`Bulk RNA-Seq` <span class="sd-badge gallery-program gallery-program-edger">edgeR</span>

Human whole blood samples stimulated with LPS, PolyIC, SEB, and control,
followed by RNA-Seq.

:::

:::{grid-item-card}
:img-top: _static/VRD-archr.png
:img-alt: ADEX interface showing VRD ArchR results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/30c0eea3-f7bb-49ae-978c-fd9293f7db3f//" target="_blank" rel="noopener noreferrer" aria-label="Explore VRD ArchR results (opens in a new tab)"></a>

{bdg-secondary}`VRD` {bdg-primary}`scATAC` <span class="sd-badge gallery-program gallery-program-archr">ArchR</span>

Standard human T-cell subtypes treated in vitro with Velcade, Revlimid,
and Dexamethasone for 24 hours, compared to a DMSO control.

:::

:::{grid-item-card}
:img-top: _static/VRD-snapatac2.png
:img-alt: ADEX interface showing VRD SnapATAC2 results with volcano and MA plots

<a class="sd-stretched-link" href="https://allenimmunology.org/hydration/proxy/vizapp/a8a9b8dd-0021-4545-8bef-7e27f0eef3cc//" target="_blank" rel="noopener noreferrer" aria-label="Explore VRD SnapATAC2 results (opens in a new tab)"></a>

{bdg-secondary}`VRD` {bdg-primary}`scATAC` <span class="sd-badge gallery-program gallery-program-snapatac2">SnapATAC2</span>

Standard human T-cell subtypes treated in vitro with Velcade, Revlimid,
and Dexamethasone for 24 hours, compared to a DMSO control.

:::

::::

---

## Current ADEX implementation at the Allen Institute

These applications are currently being hosted by the Allen Institute. For each project, each app often include tailored content to highlight the unique traits of each project while preserving the core functionalities of ADEX. Please explore the variety of applications to see how ADEX can be built upon.

Select a card to open the app in a new tab.

::::{grid} 1 1 2 3
:gutter: 3

:::{grid-item-card}
:img-top: _static/parse-deseq2.png
:img-alt: ADEX interface showing differential gene expression results from the Parse 10M Cytokines study

<a class="sd-stretched-link" href="https://apps.allenimmunology.org/aifi/resources/parse-10m-cytokines/vis/deg/" target="_blank" rel="noopener noreferrer" aria-label="Explore Parse 10M Cytokine differential results (opens in a new tab)"></a>

{bdg-secondary}`Parse 10M Cytokines` {bdg-info}`scRNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Explore differential gene expression from the Parse GigaLab cytokine
perturbation study.

:::

:::{grid-item-card}
:img-top: _static/il6-deseq2.png
:img-alt: ADEX interface showing IL-6 response results in T cells

<a class="sd-stretched-link" href="https://apps.allenimmunology.org/aifi/resources/10x-flex-il6/vis/diff/" target="_blank" rel="noopener noreferrer" aria-label="Explore 10x Flex IL-6 differential results (opens in a new tab)"></a>

{bdg-secondary}`10x Flex IL-6` {bdg-info}`scRNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Explore IL-6 responses in T cells perturbed by 88 JAK/STAT inhibitors.

:::

:::{grid-item-card}
:img-top: _static/asc-mast.png
:img-alt: ADEX interface showing antibody-secreting cell differential results

<a class="sd-stretched-link" href="https://apps.allenimmunology.org/aifi/resources/antibody-secreting-cells/vis/asc-cite-diff/" target="_blank" rel="noopener noreferrer" aria-label="Explore antibody-secreting cell subset differential results (opens in a new tab)"></a>

{bdg-secondary}`Antibody-secreting cells` {bdg-info}`scRNA-Seq` <span class="sd-badge gallery-program gallery-program-mast">MAST</span>

Explore differential gene expression across human antibody-secreting cell
subsets from a multi-omic profiling study.

:::

:::{grid-item-card}
:img-top: _static/myeloma-bone-deseq2.png
:img-alt: ADEX interface showing multiple myeloma bone marrow differential results

<a class="sd-stretched-link" href="https://apps.allenimmunology.org/aifi/insights/ndmm/vis/bmmc-deg/" target="_blank" rel="noopener noreferrer" aria-label="Explore multiple myeloma bone marrow differential results (opens in a new tab)"></a>

{bdg-secondary}`Multiple myeloma` {bdg-info}`scRNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Explore bone marrow differential gene expression from the longitudinal analysis
of therapy and microenvironment in multiple myeloma.

:::

:::{grid-item-card}
:img-top: _static/myeloma-blood-deseq2.png
:img-alt: ADEX interface showing multiple myeloma peripheral blood differential results

<a class="sd-stretched-link" href="https://apps.allenimmunology.org/aifi/insights/ndmm/vis/pbmc-deg/" target="_blank" rel="noopener noreferrer" aria-label="Explore multiple myeloma peripheral blood differential results (opens in a new tab)"></a>

{bdg-secondary}`Multiple myeloma` {bdg-info}`scRNA-Seq` <span class="sd-badge gallery-program gallery-program-deseq2">DESeq2</span>

Explore peripheral blood differential gene expression from the longitudinal
analysis of therapy and microenvironment in multiple myeloma.

:::

::::
