import re
from pathlib import Path

import polars as pl

from dash import dcc, html
import dash_ag_grid as dag

import dash_bootstrap_components as dbc

from dash_iconify import DashIconify

import src.app as adm

from src.readers.Deseq2Readers import Deseq2Factory
from src.readers.DegByCovariatesReader import DegByCovariatesFactory
from src.utils import load_markdown
from src.utils import detect_gene_annotation_type

DIFFERENTIAL_FILES = ("meta", "summaries", "adjp", "t_adjp", "log2fc", "t_log2fc", "means", "deg")
ENRICHMENT_FILES = ("results", "meta", "summaries")

# column names like "olink.panel" or "adj.P.Val" must not be read as nested paths
GRID_OPTIONS = {"suppressFieldDotNotation": True}


def mean_col(config: adm.ConfigSingleton) -> str | None:
    """Configured mean-expression column, or None when results were supplied without gene means."""
    return config.dict["adex"]["preprocess"]["differential"]["columns"].get("mean_col") or None


def output_files(config: adm.ConfigSingleton) -> dict:
    """Parquet paths written by adex-preprocess under adex.preprocess.outdir; enrichment is None when not configured.

    The differential "means" key is omitted when no mean_col is configured.
    """
    preprocess_config = config.dict["adex"]["preprocess"]
    root = Path(preprocess_config.get("outdir", ".adex"))
    differential_files = DIFFERENTIAL_FILES if mean_col(config) else tuple(k for k in DIFFERENTIAL_FILES if k != "means")
    return {
        "differential": {
            key: str(root / "differential" / f"{key.replace('_', '-')}.parquet") for key in differential_files
        },
        "enrichment": {
            key: str(root / "enrichment" / f"{key}.parquet") for key in ENRICHMENT_FILES
        } if "enrichment" in preprocess_config else None,
    }


def create_deg_components(config: adm.ConfigSingleton, delimiter: str) -> dict:

    files = output_files(config)

    def make_minimal_components(config: adm.ConfigSingleton) -> dict:

        # all finished components will be saved here and passed onto the DEG meta-class
        minimal_components = dict()

        # 1. build pvalue and enrichment score dropdowns
        dropdown_pval = create_pval_dropdown(id="dropdown_pval")
        dropdown_es = create_enrichment_score_dropdown(id="dropdown_es")

        # 2. build dropdowns for covariates
        dropdown_covariates = create_covariate_dropdowns(
            meta_df=files["differential"]["meta"],
            covariates=config["adex"].experiment.covariates,
            default_features=config.dict["adex"]["experiment"]["default_features"]
        )

        # DESeq2 column names come from preprocess output schema.
        deseq2_columns = config["adex"].preprocess.differential.columns

        # 3. build dropdown for gene selection
        dropdown_gene = create_gene_dropdown(
            file=files["differential"]["adjp"],
            gene_col=deseq2_columns.gene_col
        )

        # constant for the app's lifetime; stored so callbacks can read .data at registration time
        genes = pl.scan_parquet(files["differential"]["adjp"]).select(deseq2_columns.gene_col).unique().collect().to_series()
        species_store = dcc.Store("species", data=config.dict["adex"]["experiment"]["species"])
        gene_annotation_type_store = dcc.Store("gene-annotation-type", data=detect_gene_annotation_type(genes))

        # 4. create callback to use covariate values to parse DEG meta.parquet to get a barcode
        barcode_alert = dbc.Alert(
            children="",
            id="barcode_alert",
            is_open=False,
            color='danger',
            fade=True,
            dismissable=False
        )

        # 5. volcano plot for deg...
        # breakpoint()
        volcano_deg_plot = adm.VolcanoPlot(
            id="volcano_deg",
            section_title="Differential Gene Expression",
            p_col=deseq2_columns.padj_col,
            lfc_col=deseq2_columns.lfc_col,
            gene_col=deseq2_columns.gene_col
        )

        # 6. define how to load deseq2 data
        Deseq2Factory().select_reader(
            input_files=files["differential"],
            file_type=config["adex"].data.differential.specifications.file_type,

            p_col=deseq2_columns.padj_col,
            lfc_col=deseq2_columns.lfc_col,
            gene_col=deseq2_columns.gene_col,
            store="volcano-deg-df",
            delimiter=delimiter,
        )

        # 6. table for deg...
        volcano_deg_grid = dag.AgGrid(id="volcano_deg_grid", dashGridOptions=GRID_OPTIONS)

        # 7. table for covariates
        covariates_df_grid = dag.AgGrid(id="covariates_df_grid", dashGridOptions=GRID_OPTIONS)

        # add components to the minimal_components dictionary
        minimal_components["dropdown_plot_filters"] = tuple([dropdown_pval, dropdown_es])
        minimal_components["dropdown_covariates"] = dropdown_covariates
        minimal_components[dropdown_gene.id] = dropdown_gene
        minimal_components["barcode_alert"] = barcode_alert
        minimal_components[volcano_deg_plot.id] = volcano_deg_plot
        minimal_components[volcano_deg_grid.id] = volcano_deg_grid
        minimal_components[covariates_df_grid.id] = covariates_df_grid
        minimal_components[species_store.id] = species_store
        minimal_components[gene_annotation_type_store.id] = gene_annotation_type_store

        return minimal_components

    def make_optional_components(config: adm.ConfigSingleton) -> dict:
        """
        optional_components is a dictionary that looks like this:
        
        {
            "optional": [gene_panel class, volcano_enrichment, ...]
        }

        The minimal components dict gets updated with this dict to
        get assembled into the all_components.

        """

        optional_components = {}
        deseq2_columns = config["adex"].preprocess.differential.columns

        # include a gene panel if specified
        try:
            if config.app.modules.gene_panel:
                gene_panel = adm.GenePanel(id="gene_panel", gene_info_id="gene_info_panel")
                optional_components[gene_panel.id] = gene_panel
        except AttributeError as e:
            print(e)
            pass

        # include covariates help panel if specified
        try:
            if config.app.modules.covariate_help:
                covariate_help_tooltip = load_markdown(config.app.modules.covariate_help)
                optional_components["covariate_help_tooltip"] = covariate_help_tooltip
        except AttributeError as e:
            print(e)
            pass

        # include an MA plot if specified and gene means were supplied
        try:
            if config["adex"].data.differential.specifications.ma_plot and mean_col(config) is None:
                print("WARNING: ma_plot is enabled but columns.mean_col is not set; the MA plot will not be shown.")

            elif config["adex"].data.differential.specifications.ma_plot:

                # initialize plot
                ma_plot = adm.MAPlot(
                    id="ma_plot",
                    section_title="MA Plot",
                    mean_col=mean_col(config),
                    lfc_col=deseq2_columns.lfc_col,
                    gene_col=deseq2_columns.gene_col,
                )

                # add component and store to output dict
                optional_components["ma-df-store"] = dcc.Store("ma-df-store")
                optional_components[ma_plot.id] = ma_plot

        except AttributeError as e:
            print(e)
            pass

        # include pseudobulk plot if specified
        try:
            if config["adex"].data.pseudobulk:
                
                pb = adm.BoxPlot(
                    id="boxplot_pb",
                    title="Pseudobulk Gene Expression"
                )

                # establish data-loader
                if config["adex"].data.pseudobulk.specifications.file_type == 'parquet':
                    adm.PseudoBulkLoaderParquet(
                        file_type=config["adex"].data.pseudobulk.specifications.file_type,
                        pseudobulk_meta_file=config["adex"].data.pseudobulk.files.pseudobulk_meta,
                        pseudobulk_file=config["adex"].data.pseudobulk.files.pseudobulk,
                        perturbation=config["adex"].data.pseudobulk.specifications.perturbation.experiment,
                        control=config["adex"].data.pseudobulk.specifications.perturbation.control,
                        bulk_label=config["adex"].data.pseudobulk.specifications.bulk_label,
                        store="pb-df-store",
                        depends_on_covariates=config["adex"].preprocess.pseudobulk.depends_on_covariates,
                        delimiter=delimiter,
                    )

                optional_components["pb-df-store"] = dcc.Store("pb-df-store")
                optional_components["pb_df_grid"] = dag.AgGrid(id="pb_df_grid", dashGridOptions=GRID_OPTIONS)
                optional_components[pb.id] = pb

        except AttributeError as e:
            print("Omitting pseudobulk module from adex.")
            pass

        try:
            if files["enrichment"]:

                # since there are different sources of gsea, the app needs to generate the
                # volcano plot interactively. The p_col and lfc_col will be dynamically change
                # based on the input JSON, but the plot should still be generated and placed
                # into the app layout. This is a good example where the data source can change,
                # but Dash and ADEX can still accommodate for these changes. therefore, the p_col
                # and lfc_col values are initially currently empty. 

                enrichment_p_col = config["adex"]["preprocess"]["enrichment"]["columns"]["padj_col"]
                enrichment_es_col = config["adex"]["preprocess"]["enrichment"]["columns"]["es_col"]
                enrichment_source_col = config["adex"]["preprocess"]["enrichment"]["columns"]["source_col"]
                enrichment_analysis_type = config["adex"]["preprocess"]["enrichment"]["analysis_type"].lower()

                section_title_mapping = {
                    "gsea": "GSEA Results",
                    "ora": "ORA Results",
                    "go": "GO Results"
                }

                volcano_enrichment = adm.VolcanoPlot(
                    id="volcano_enrichment",
                    section_title=section_title_mapping[enrichment_analysis_type],
                    p_col=enrichment_p_col,
                    lfc_col=enrichment_es_col
                )

                # establish choices of GSEA databases by looking into config file
                gsea_results_file = files["enrichment"]["results"]
                gsea_db_options = sorted(pl.scan_parquet(gsea_results_file).select(enrichment_source_col).unique().collect().to_series().to_list())

                # create dd to specify GSEA source
                dropdown_pathway_source = create_pathway_source_dropdown(
                    options=gsea_db_options,
                    id="dropdown_pathway_source"
                )

                # additional components for gsea settings
                sticky_pathway_checkbox = [
                    dbc.Checkbox(
                        id="sticky-pathway-checkbox",
                        value=True,
                        style={
                            'display': 'inline-block',
                        }
                    )
                ]

                # 9. choose between view pathway members or leadingEdge genes.
                pathway_gene_set_radio = [
                    dbc.RadioItems(
                        options=[
                            {"label": "Leading edge genes", "value": "leadingEdge"},
                            {"label": "Pathway genes", "value": "Pathway Genes"}
                        ],
                        inline=True,
                        value="leadingEdge",
                        id="pathway_gene_set_radio"
                    )
                ]

                # create dd to specify GSEA pathway selection
                dropdown_pathway = create_pathway_dropdown(id="dropdown_pathway")
                optional_components[dropdown_pathway.id] = dropdown_pathway

                # place all created components to output dict
                optional_components["gsea-df-store"] = dcc.Store("gsea-df-store")
                optional_components["gsea_df_grid"] = dag.AgGrid(id="gsea_df_grid", dashGridOptions=GRID_OPTIONS)
                optional_components[dropdown_pathway_source.id] = dropdown_pathway_source
                optional_components["sticky_pathway_checkbox"] = sticky_pathway_checkbox
                optional_components["pathway_gene_set_radio"] = pathway_gene_set_radio

                optional_components[volcano_enrichment.id] = volcano_enrichment

        except AttributeError as e:
            print("Omitting gsea module from adex.")
            pass

        try:
            if config["adex"].data.differential.specifications.deg_by_covariates:

                # visualize a gene's expression across all covariates
                deg_by_covariates_plot = adm.VolcanoPlot(
                    id='deg_by_covariates_plot',
                    section_title='Gene Expression Across All Conditions',
                    p_col=deseq2_columns.padj_col,
                    lfc_col=deseq2_columns.lfc_col,
                    gene_col=deseq2_columns.gene_col
                )

                # select data reader for this plot
                DegByCovariatesFactory().select_reader(
                    input_files=files["differential"],
                    file_type=config["adex"].data.differential.specifications.file_type,

                    p_col=deseq2_columns.padj_col,
                    lfc_col=deseq2_columns.lfc_col,
                    delimiter=delimiter,
                )

                # create the modal that houses the plot
                deg_by_covariates_modal = dbc.Modal(
                    [
                        dbc.ModalHeader("", close_button=True),
                        dbc.ModalBody(deg_by_covariates_plot.ui),
                        dbc.ModalFooter([
                            html.Span("This plot shows a gene's expression across every condition, and can be helpful to answer the question:"),
                            html.B("In which condition is my gene of interest differentially expressed?"),
                            html.P("Click a point to change a set of experimental covariates.")
                            ]
                        )
                    ],
                        id="deg_by_covariates_modal",
                        is_open=False,
                        centered=True,
                        size='lg',
                        fade=True
                )

                # create the button that pulls up this plot
                deg_by_covariates_button = dbc.Button(
                    children=[
                        DashIconify(icon="ri:stack-line", height=24, width=24),
                        "Gene Expression for all Conditions"
                    ],
                    id="deg_by_covariates_button",
                    outline=True,
                    color="primary",
                    style={'width': '100%'}
                )

                # include stores and components into optional_components dict
                optional_components["deg-by-covariates-df-store"] = dcc.Store("deg-by-covariates-df-store")

                optional_components[deg_by_covariates_plot.id] = deg_by_covariates_plot
                optional_components[deg_by_covariates_modal.id] = deg_by_covariates_modal
                optional_components[deg_by_covariates_button.id] = deg_by_covariates_button

        except KeyError as e:
            print("Omitting deg's by covariates module from adex.")
            pass

        try:
            if config["adex"].data.differential.specifications.summaries_plot.make:

                const_covariates = config["adex"].data.differential.specifications.summaries_plot.const_covariates
                vary_covariate = config["adex"].data.differential.specifications.summaries_plot.vary_covariate

                deg_summaries_plot = adm.DegSummariesPlot(
                    id="deg_summaries_plot",
                    section_title=f"Number of Differential Genes by {vary_covariate[0]}",
                    const_covariates = config["adex"].data.differential.specifications.summaries_plot.const_covariates,
                    vary_covariate = config["adex"].data.differential.specifications.summaries_plot.vary_covariate
                )

                # save these variables into the object for later use
                deg_summaries_plot.const_covariates = const_covariates
                deg_summaries_plot.vary_covariate = vary_covariate

                deg_summaries_modal = dbc.Modal(
                    [
                        dbc.ModalHeader("", close_button=True),
                        dbc.ModalBody(deg_summaries_plot.ui),
                        dbc.ModalFooter([
                            html.Span("This plot shows number of differential genes across all cell types given prior covariates selection, and can be helpful to answer the question:"),
                            html.B("Setting all other covariates as constants, what are the number of differential genes by cell type?"),
                            html.P("Clicking a bar will change the cell type and affect downstream plots."),
                            ])
                    ],
                        id="deg_summaries_modal",
                        is_open=False,
                        centered=True,
                        dialog_style={
                            'maxWidth': 'none',
                            'width': '85vw'
                        }
                )

                deg_summaries_button = dbc.Button(
                    [
                        DashIconify(icon="ri:bar-chart-2-line", height=24, width=24),
                        " ",
                        f"Differential Gene Counts by {vary_covariate[0]}"
                    ],
                    id="deg_summaries_button",
                    outline=True,
                    color="primary",
                    style={'width': '100%'}
                )

                optional_components["deg-summaries-store"] = dcc.Store('deg-summaries-store')

                optional_components[deg_summaries_plot.id] = deg_summaries_plot
                optional_components[deg_summaries_modal.id] = deg_summaries_modal
                optional_components[deg_summaries_button.id] = deg_summaries_button

        except KeyError as e:
            print("Omitting summaries plot module from adex.")
            pass

        return optional_components

    # invoke all sub-functions
    minimal_components = make_minimal_components(config)
    optional_components = make_optional_components(config)

    # merge minimal and optional dicts together. this feature only available in Python 3.9+
    all_components = minimal_components | optional_components

    return all_components

# supporting functions ----------------------------------------------------------------------------

def create_pval_dropdown(
    id="dropdown_pval",
    label="P-Value Cutoff",
    options=[ x/100.0 for x in range(5, 25, 5) ],
    **kwargs
    ):

    # create dropdown pvalue
    dropdown_pval = adm.DropDown(
        id=id,
        label=label,

        options=options,
        value=options[0],
        multi=False,
        clearable=False,
        **kwargs
    )

    return dropdown_pval

def create_enrichment_score_dropdown(
        id="dropdown_es",
        label="Log2FC Cutoff",
        options=[ x/100.0 for x in range(5, 25, 5) ][::-1],
        **kwargs
    ):

    dropdown_es = adm.DropDown(
        id=id,
        label=label,

        options=options,
        value=options[0],
        multi=False,
        clearable=False,
        **kwargs
    )

    return dropdown_es

def create_covariate_dropdowns(meta_df, covariates: list, default_features: dict = None):

    dropdown_covariates = list()
    meta_df = pl.read_parquet(meta_df)

    for covariate in covariates:

        # Dash IDs can't contain "." or "{"; covariate labels are read from config, not the ID
        dd_id = "dropdown_" + re.sub(r"[\s.{}]", "__", covariate)

        # the options for a dropdown is the sorted values in the metadata df column of that covariate.
        options = sorted(meta_df[covariate].unique().to_list())

        # use default_features value if provided and valid, otherwise fall back to first option
        default_value = default_features.get(covariate, options[0]) if default_features else options[0]
        value = default_value if default_value in options else options[0]

        # create one dd per covariate
        dd = adm.DropDown(
            id=dd_id,
            label=covariate,
            options=options,
            value=value,
            multi=False,
            clearable=False
        )

        # dropdown_covariates list
        dropdown_covariates.append(dd)

    return tuple(dropdown_covariates)

def create_gene_dropdown(file, id="dropdown_gene", label="Gene", gene_col="Gene", **kwargs):

    # build gene dropdown
    options=pl.scan_parquet(file).select(gene_col).sort(by=gene_col).collect().to_series().to_list()

    dropdown_gene = adm.DropDown(
        id=id,
        label=label,

        options=options,
        multi=False,
        clearable=True,
        placeholder='Select a gene',
        **kwargs
    )

    # NOTE: While this component affects the value of gene-selection-store,
    # the logic to write to the gene store is located in the GeneSelectionMediator class.

    return dropdown_gene

def create_pathway_source_dropdown(options: list, id="dropdown_pathway_source", label="Pathway Source"):

    dropdown_pathway_source = adm.DropDown(
        id=id,
        label=label,
        options=options,
        value=options[0],
        multi=False,
        clearable=False
    )

    return dropdown_pathway_source

def create_pathway_dropdown(id="dropdown_pathway", label="Pathway"):

    # initally has None value but gets immediately initialized once the GSEA source is determined
    dropdown_pathway = adm.DropDown(
        id=id,
        label=label,
        multi=False,
        clearable=True,
        placeholder='Select a Pathway'
    )

    return dropdown_pathway
