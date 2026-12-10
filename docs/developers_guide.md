# Developer's Guide

This section is intended for contributors and maintainers working on the ADEX project.

## Data Preprocess

ADEX receives a csv.gz file of differential results with additional columns of covariates, and transforms that data into [Apache Parquet](https://parquet.apache.org/) files for fast and selective read operations. ADEX splits data preprocessing by input data type into files found in `src/preprocessors`:

* deseq2.py
* enrichment.py
* pseudobulk.py

The parent output folder is selected by `--outdir`, then `adex.preprocess.outdir`,
then the default `.adex`. Processors write to `differential`, `enrichment`, and
`pseudobulk` subfolders; downloaded gene sets go in `databases`. Differential
and enrichment output paths are generated during preprocessing and saved to the
configuration for the app. Do not predeclare `adex.data.differential.files`.

## ADEX Application

ADEX web applications are build upon [Python](https://www.python.org/), and component interactions are defined using [Python Dash](https://dash.plotly.com/). A web server is then established and served from the local browser using a step-wise procedure:

1. Create visual components (create_deg_components.py)
    * Read configuration file to create minimal components (headers, css styling, help pages, differential results) and optional components (GSEA results)
    * Load relevant data-loading callbacks from `src/readers`
    * After creating visual components, save all components into a dictionary and pass the results to the next step.
2. Create visual layout (create_deg_layout.py)
    * Define the visual layout of the application.
    * Given a dictionary of components, place them into the layout.
    * Create dcc.Store objects to keep track of app 'state' in the user browser
3. Define component interactions (create_deg_callbacks.py)
    * Assign component behavior to the app header, help page, startup modal, and theme.
    * Define [callbacks](https://dash.plotly.com/basic-callbacks) to plot graphs based on user changes.
    * Complex plot-plot/plot-data interactions and error-catching logic were established using callbacks with the [mediator design pattern](https://refactoring.guru/design-patterns/mediator) in `src/mediators`.
4. Serialize shareable state into the URL (create_url_state_callbacks.py)
    * User inputs (covariates, gene, cutoffs, pathway, foreground and background colors, and light/dark theme) are mirrored into the [URL query string](https://dash.plotly.com/urls) so users can share results by copying the browser URL.
    * On page load, valid query parameters are applied to the controls; absent or invalid appearance parameters leave the current defaults or saved theme unchanged. All derived state is recomputed by the normal callback chain.

## Local development

Install project dependencies using uv, and depending on your tasks, follow the recommendations below:
* If adding new data types, edit files related to preprocess.py, create_deg_components.py, and downstream modules.
* If modifying app behavior, edit create_deg_callbacks.py
* If debugging a preprocessing error, look into preprocess.py
* If starting a local documentation site with hot reloading, run `uv run sphinx-autobuild docs build` in the command line. The generated site is written to `build/html/`.
