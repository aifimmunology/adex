import sys
import os
import re
from io import BytesIO
from json import dumps
from base64 import b64encode, b64decode

from dash import html, Input, Output, State, callback, clientside_callback, ctx, ALL, no_update, Patch

import plotly.io as pio
import plotly.graph_objects as go
from plotly.express import scatter

from dash_iconify import DashIconify

import polars as pl

import src.app as adm

from src.utils import highlight_point_with_label
from src.utils import make_ag_grid_column_filters
from src.utils import hex_to_rgba
from src.utils import serialize_lazyframe
from src.utils import deserialize_lazyframe
from src.utils import patch_figure_theme
from src.utils import gene_highlight_fields
from src.utils import pathway_highlight_fields
from src.utils import add_gene_pathway_slots
from src.utils import write_gene_pathway_figure
from src.utils import write_gene_pathway_patch
from src.utils import labeled_point_fields
from src.utils import add_labeled_point_slot
from src.utils import write_labeled_point_figure
from src.utils import write_labeled_point_patch

from components.create_deg_components import output_files
from src.mediators.GeneSelectionMediator import GeneSelectionMediator
from src.mediators.PathwaySelectionMediator import PathwaySelectionMediator
from src.app.plots.colors import DEFAULT_BACKGROUND_COLOR, DEFAULT_FOREGROUND_COLOR, point_colors

# override plot background in plotly_dark template
pio.templates["plotly_dark"].layout.plot_bgcolor = "#212529"
pio.templates["plotly_dark"].layout.paper_bgcolor = "#212529"


def create_startup_settings_callbacks(has_startup_modal: bool):
    @callback(
        Output("startup-modal-store", "data"),
        Output("display-startup-message", "value"),
        Output("startup-modal", "is_open"),
        Input("startup-modal-store", "data"),
        Input("display-startup-message", "value"),
    )
    def update_startup_settings(stored_preference, selection):
        if ctx.triggered_id == "display-startup-message":
            return "display" in (selection or []), no_update, no_update
        display = stored_preference is not False
        return no_update, ["display"] if display else [], has_startup_modal and display


def create_deg_callbacks(config: adm.ConfigSingleton, components: dict, delimiter: str):
    """
    The following sub-functions will define the 
    front and back-end behaviors of the app.
    """

    create_startup_settings_callbacks(
        bool(config.dict.get("app", {}).get("modules", {}).get("startup_modal_content"))
    )

    def create_layout_callbacks():
        """
        Required callbacks for the app layout to work correctly.
        """

        close_sidebar_icon = DashIconify(icon="bxs:left-arrow")
        open_sidebar_icon = DashIconify(icon="bxs:right-arrow")

        @callback(
            Output("backgroundColor", "data"),
            Output("foregroundColor", "data"),
            Output("background-color-input", "value", allow_duplicate=True),
            Output("foreground-color-input", "value", allow_duplicate=True),
            Output("color-options-error", "is_open"),
            Output("color-options-error", "children"),
            Input("submit-color-options", "n_clicks"),
            Input("reset-background-color", "n_clicks"),
            Input("reset-foreground-color", "n_clicks"),
            State("background-color-input", "value"),
            State("foreground-color-input", "value"),
            prevent_initial_call=True,
        )
        def update_color_options(submit_clicks, reset_background_clicks, reset_foreground_clicks, background, foreground):
            """Reset the inputs to defaults, or validate and apply both submitted colors."""
            if ctx.triggered_id in ("reset-background-color", "reset-foreground-color"):
                return no_update, no_update, DEFAULT_BACKGROUND_COLOR, DEFAULT_FOREGROUND_COLOR, False, ""
            if not all(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value) for value in (background, foreground)):
                return no_update, no_update, no_update, no_update, True, "Enter both colors as six-digit hex values, for example #3577B4."
            return background.upper(), foreground.upper(), no_update, no_update, False, ""

        @callback(
            Output("background-color-preview", "style"),
            Output("foreground-color-preview", "style"),
            Input("backgroundColor", "data"),
            Input("foregroundColor", "data"),
        )
        def preview_color_options(background, foreground):
            return {"backgroundColor": background}, {"backgroundColor": foreground}

        # use dark favicon in light mode and vice versa
        clientside_callback(
            """
            (light) => {
                // replace the <link> rather than editing href, otherwise browsers keep the cached icon
                document.querySelectorAll("link[rel~='icon']").forEach((el) => el.remove());
                const link = document.createElement("link");
                link.rel = "icon";
                link.type = "image/svg+xml";
                link.href = light
                    ? "/assets/images/AI_lens_black.svg"
                    : "/assets/images/AI_lens_white.svg";
                document.head.appendChild(link);
            }
            """,
            Input("toggle-dark-mode", "value"),
        )

        @callback(
            Output("sidebar", "className"),
            Output("main-content", "className"),
            Output("pull-tab", "className"),
            Output("pull-tab", "children"),
            Output("pull-tab-popover", "children"),
            Input("pull-tab", "n_clicks"),
            State("sidebar", "className"),
            prevent_initial_call=True
        )
        def toggle_sidebar(n, sidebar_class):
            """
            Open and close the sidebar.
            """
            if "collapsed" in sidebar_class:
                return (
                    "sidebar",
                    "main-content",
                    "pull-tab",
                    close_sidebar_icon,
                    "Collapse side panel"
                )
            else:
                return (
                    "sidebar collapsed",
                    "main-content expanded",
                    "pull-tab collapsed",
                    open_sidebar_icon,
                    "Expand side panel"
                )

        @callback(
            Output("barcode_alert", "is_open"),
            Output("barcode_alert", "children"),
            Input("barcode", "data")
        )
        def raise_barcode_error(barcode):

            if barcode is None:
                icon=DashIconify(icon="material-symbols:error-outline", height=26)
                header = html.Div(
                    [
                        html.Div(icon, style={'marginRight': '5px'}),
                        html.H4("Covariate Mismatch Error")
                    ],
                    style={'display': 'inline-flex'}
                )
                message_1 = html.P(
                    "Your experimental conditions did not lead to a valid analysis result! \
                    Please inspect the 'Covariates' table to find valid combinations of \
                    covariates."
                )
                message_2 = html.P(
                    "This error message will go away once a valid set of \
                    covariates is selected. Beware of interpreting any data \
                    interpretation at the moment!",
                    className='mb-0'
                )
                content=html.Div(
                    [
                        header,
                        html.Hr(),
                        message_1,
                        message_2
                    ]
                )

                return True, content
            else:
                return False, None
            

    def create_minimal_deg_callbacks(components: dict):

        # covariates --> covariate-values
        @callback(
            Output("covariate-values", "data"),
            [Input(component.id, "value") for component in components['dropdown_covariates']],
            prevent_initial_call='initial_duplicate'
        )
        def defineCovariateValues(*args):
            """
            Expected outputs are the values of the independent variables in tuple format.
            """
            return args

        # covariate-values --> barcode
        @callback(
            Output("barcode", "data"),
            Input("covariate-labels", "data"),
            Input("covariate-values", "data"),
            State("covariates-df-store", "data"),
            prevent_initial_call=True
        )
        def parse_barcode(labels, values, df):
            """
            Look through meta.parquet file to find a barcode.
            If successful, return a string; else return None.
            """

            # read meta.parquet file
            df = deserialize_lazyframe(df).collect()

            # filter dataframe
            if len(labels) == len(values):
                for lab, val in zip(labels, values):
                    df = df.filter(pl.col(lab) == val)
            else:
                sys.exit("Mismatch between number of covariates and values! " \
                "Check for errors in the pattern-matching callbacks")

            # count number of rows post filtering
            n_barcodes = df.shape[0]

            # return barcode if only one match
            if n_barcodes == 1:
                return delimiter.join(values)

            # return None if no match
            elif n_barcodes == 0:
                return None

            # if there are multiple matching barcodes, raise an error!
            elif n_barcodes >1:
                sys.exit("ERROR: multiple matching covariate barcodes detected! " \
                "Please inspect experimental setup and configuration.")
                return None

        # pval slider --> pval-cutoff-store
        @callback(
            Output("p-cutoff-store", "data"),
            Input("slider_pval", "value")
        )
        def return_pval_cutoff_store(value):
            """
            Slider is in -log10(p); expected output is the p-value cutoff as a float
            """
            return value

        # log2fc slider --> log2fc-cutoff-store
        @callback(
            Output("es-cutoff-store", "data"),
            Input("slider_es", "value")
        )
        def return_es_cutoff_store(value):
            """
            Expected output is the enrichment score cutoff as a float
            """
            return value

        # DESeq2 data-loading schema if a callback and not an object.

        # DESeq2 volcano callback to plot figure
        volcano_deg_plot = components["volcano_deg"]

        # The volcano figure is driven by two callbacks that share the same
        # fixed figure layout:
        #   * plot_volcano_deg  -> full (re)build when the data or colors change.
        #   * patch_volcano_deg -> lightweight Patch for theme / gene / pathway
        #                          changes (no full regeneration).
        #
        # Both manipulate the same dedicated "highlight" slots, addressed by
        # negative index so they are stable regardless of how many base
        # category traces the scatter produces:
        #   * data[-2]              -> pathway-member highlight trace
        #   * data[-1]              -> selected-gene highlight trace
        #   * layout.annotations[-1] -> selected-gene text label

        @callback(
            Output(volcano_deg_plot.id, 'figure'),
            Input('volcano-deg-df', 'data'),
            Input('backgroundColor', 'data'),
            Input('foregroundColor', 'data'),
            State('toggle-dark-mode', 'value'),
            State('pathway-selection-store', 'data'),
            State('gene-selection-store', 'data'),
            State('pathway-gene-store', 'data'),
            State('es-cutoff-store', 'data'),
            State('p-cutoff-store', 'data'),
            prevent_initial_call=True
        )
        def plot_volcano_deg(
            df,
            background_color,
            foreground_color,
            light,
            pathway_selection_store,
            gene,
            pathway_gene_store,
            es_cutoff,
            p_cutoff
        ):
            """Full (re)build of the base figure."""

            # import data
            if df is None:
                return no_update
            df = deserialize_lazyframe(df).collect()
            color_map = point_colors(background_color, foreground_color)

            # create plot
            fig = volcano_deg_plot.plot(
                data_frame = df,
                template="plotly_white" if light else "plotly_dark",
                custom_data=[volcano_deg_plot.gene_col, volcano_deg_plot.p_col],
                color_map=color_map,
                es_cutoff=es_cutoff,
                p_cutoff=p_cutoff,
            )

            # format hover template
            fig.update_traces(
                hovertemplate=
                    '<b>%{customdata[0]}</b>' + '<br><br>' +
                    f'<b>{volcano_deg_plot.p_col}: </b>' + '%{customdata[1]:.2e}' + '<br>' +
                    f'<b>{volcano_deg_plot.nlp_col}: </b> ' + '%{y:.2f}' + '<br>' +
                    f'<b>{volcano_deg_plot.lfc_col}: </b> ' + '%{x:.2f}' + '<br>' +
                    "<extra></extra>",
            )

            # add gene expression direction labels (annotations [0] and [1])
            left_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=foreground_color, text=df["Foreground"][0])
            right_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=background_color, text=df["Background"][0])
            fig.add_annotation(text=left_annotation_text, showarrow=False, x=1, y=1.05, xanchor='right', yanchor='top', xref='paper', yref='paper', font=dict(size=16))
            fig.add_annotation(text=right_annotation_text, showarrow=False, x=0, y=1.05, xanchor='left', yanchor='top', xref='paper', yref='paper', font=dict(size=16))

            # add highlight placeholder slots and populate from current selection
            # state so a data refresh preserves any active pathway / gene highlight.
            add_gene_pathway_slots(fig)
            write_gene_pathway_figure(
                fig,
                pathway_highlight_fields(df, volcano_deg_plot, pathway_selection_store, pathway_gene_store, volcano_deg_plot.lfc_col, volcano_deg_plot.nlp_col, color_map),
                gene_highlight_fields(df, volcano_deg_plot, gene, volcano_deg_plot.lfc_col, volcano_deg_plot.nlp_col, color_map),
                gene,
                missing_warning=True,
            )

            return fig

        @callback(
            Output(volcano_deg_plot.id, 'figure', allow_duplicate=True),
            Input('toggle-dark-mode', 'value'),
            Input('pathway-selection-store', 'data'),
            Input('gene-selection-store', 'data'),
            Input('pathway-gene-store', 'data'),
            State('volcano-deg-df', 'data'),
            State('backgroundColor', 'data'),
            State('foregroundColor', 'data'),
            prevent_initial_call=True
        )
        def patch_volcano_deg(
            light,
            pathway_selection_store,
            gene,
            pathway_gene_store,
            df,
            background_color,
            foreground_color,
        ):
            """Lightweight Patch for theme / gene / pathway changes. Writes into
            the dedicated highlight slots without regenerating the base scatter."""

            patched = Patch()

            # theme toggle
            patched['layout']['template'] = pio.templates["plotly_white" if light else "plotly_dark"]

            # nothing to highlight until the base figure exists.
            if df is None:
                return patched

            # highlight coordinates require the data, taken as State (no rebuild).
            df = deserialize_lazyframe(df).collect()
            color_map = point_colors(background_color, foreground_color)

            write_gene_pathway_patch(
                patched,
                pathway_highlight_fields(df, volcano_deg_plot, pathway_selection_store, pathway_gene_store, volcano_deg_plot.lfc_col, volcano_deg_plot.nlp_col, color_map),
                gene_highlight_fields(df, volcano_deg_plot, gene, volcano_deg_plot.lfc_col, volcano_deg_plot.nlp_col, color_map),
                gene,
                missing_warning=True,
            )

            return patched

        # another callback to configure behavior of covariates_df_grid
        @callback(
            [Output(comp.id, "value") for comp in components["dropdown_covariates"]],
            Input("covariates_df_grid", "cellClicked"),
            Input("covariates-df-store", "data"),
            Input("covariate-labels", "data"),
            prevent_initial_call=True
        )
        def covariate_df_change_covariate_values(grid_click, df, labels):

            if grid_click:

                # get rowId from user click. not rowIndex because
                # that changes value if the table is sorted or filtered
                row_index = int(grid_click["rowId"])
                
                # import dataframe as lazyframe
                df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

                # slice lazyframe by index, then get covariate values given labels
                df = df.with_row_index().filter(pl.col("index") == row_index).select(labels)

                # collect first (and only) row in the dataframe into a tuple.
                covariate_tuple = df.collect().row(0)

                return covariate_tuple

            else:
                return no_update

        # DEG AgGrid Table
        @callback(
            Output("volcano_deg_grid", "rowData"),
            Output("volcano_deg_grid", "columnDefs"),
            Output("volcano_deg_grid", "className"),
            Output("volcano_deg_grid", "getRowStyle"),
            Output("volcano_deg_grid", "scrollTo"),
            Input("volcano-deg-df", "data"),
            Input("gene-selection-store", "data"),
            Input("toggle-dark-mode", "value"),
            Input("tertiary-tabs", "active_tab"),
            Input("volcano_deg_grid", "columnState"),
            Input("volcano_deg_grid", "filterModel"),
            prevent_initial_call=True
        )
        def deg_df_grid_callback(
            df,
            gene,
            light,
            active_tab,
            column_state,
            filter_model
        ):

            # import data
            df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

            # define all column fields
            fields = make_ag_grid_column_filters(df)

            # table theme
            className = "ag-theme-alpine" if light else "ag-theme-alpine-dark"

            if gene is None:
                scroll_index = None
                row_style = None
            else:

                # filter for feature
                filtered_df = df.with_row_index().filter(
                    pl.col(volcano_deg_plot.gene_col) == gene
                ).collect()

                if filtered_df.is_empty():
                    scroll_index = None
                    row_style = None
                else:

                    # make scroll index
                    data_row = df.filter(
                        pl.col(volcano_deg_plot.gene_col) == gene
                    )

                    scroll_index = {
                        'data': data_row.collect().to_dicts()[0],
                        'rowPosition': 'middle'
                    }

                    # make row style
                    row_style = {
                        "styleConditions": [{
                            "condition": (f"params.data[{dumps(volcano_deg_plot.gene_col)}] === {dumps(gene)}"),
                            "style": {"backgroundColor": "rgba(25, 118, 210, 0.40)"}
                        }]
                    }
            # trigger callback if active tab
            if active_tab == "DEG Table":
                return df.collect().to_dicts(), fields, className, row_style, scroll_index

            # return tbl properties
            return df.collect().to_dicts(), fields, className, row_style, scroll_index

        @callback(
            Output("covariates_df_grid", "rowData"),
            Output("covariates_df_grid", "columnDefs"),
            Output("covariates_df_grid", "className"),
            Output("covariates_df_grid", "getRowStyle"),
            Output("covariates_df_grid", "scrollTo"),
            Input("covariates-df-store", "data"),
            Input("barcode", "data"),
            Input("toggle-dark-mode", "value"),
            Input("tertiary-tabs", "active_tab"),
            Input("covariates_df_grid", "columnState"),
            Input("covariates_df_grid", "filterModel"),
            prevent_initial_call=True
        )
        def covariates_df_grid_callback(
            df,
            barcode,
            light,
            active_tab,
            column_state,
            filter_model
        ):

            # import data
            df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

            # no update if barcode is not formed well
            if barcode is None:
                return no_update

            # table theme
            className = "ag-theme-alpine" if light else "ag-theme-alpine-dark"

            # make row style
            row_style = {
                "styleConditions": [{
                    "condition": f"params.data.barcodes === '{barcode}'",
                    "style": {"backgroundColor": "rgba(25, 118, 210, 0.40)"}
                }]
            }

            # make scroll index
            data_row = df.filter(
                pl.col("barcodes") == barcode
            )

            scroll_index = {
                'data': data_row.collect().to_dicts()[0],
                'rowPosition': 'middle'
            }

            # define all column fields
            fields = make_ag_grid_column_filters(df, exclude=["barcodes"])

            # trigger callback if active tab
            if active_tab == "Covariates":
                return df.collect().to_dicts(), fields, className, row_style, scroll_index

            # return tbl properties
            return df.collect().to_dicts(), fields, className, row_style, scroll_index

        # another callback to configure behavior of covariates_df_grid
        @callback(
            [Output(comp.id, "value", allow_duplicate=True) for comp in components["dropdown_covariates"]],
            Input("covariates_df_grid", "cellClicked"),
            Input("covariates-df-store", "data"),
            Input("covariate-labels", "data"),
            prevent_initial_call=True
        )
        def covariate_df_change_covariate_values(grid_click, df, labels):

            if grid_click:

                # get rowId from user click. not rowIndex because
                # that changes value if the table is sorted or filtered
                row_index = int(grid_click["rowId"])
                
                # import dataframe as lazyframe
                df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

                # slice lazyframe by index, then get covariate values given labels
                df = df.with_row_index().filter(pl.col("index") == row_index).select(labels)

                # collect first (and only) row in the dataframe into a tuple.
                covariate_tuple = df.collect().row(0)

                return covariate_tuple

            else:
                return no_update

        # gene selection mediator
        gene_selection_mediator = GeneSelectionMediator()
        gene_selection_mediator.mediate(
            deg_plot=volcano_deg_plot,
            dropdown_gene=components["dropdown_gene"],
            ma_plot=components.get("ma_plot"),
        )

    def create_optional_deg_callbacks(config: adm.ConfigSingleton, components: dict):
        
        if components.get("ma_plot"):

            ma_plot=components["ma_plot"]

            # config is only necessary to get file locations.
            # should they be defined upon component creation?
            # aka added as a class attribute...

            @callback(
                Output("ma-df-store", "data"),
                Input("barcode", "data"),
                Input("es-cutoff-store", "data"),
                Input("p-cutoff-store", "data"),
                prevent_initial_call=True
            )
            def ma_df(barcode, es_cutoff, p_cutoff):

                if barcode is None:
                    return no_update

                log2fc = pl.scan_parquet(output_files(config)["differential"]["log2fc"])
                means = pl.scan_parquet(output_files(config)["differential"]["means"])
                adjp = pl.scan_parquet(output_files(config)["differential"]["adjp"])
                foreground = barcode.split(delimiter)[0]
                background = barcode.split(delimiter)[1]

                # read gene means and log2fc
                df = pl.concat([
                    means.select([ma_plot.gene_col, barcode]).rename({barcode: ma_plot.mean_col}),
                    log2fc.select([ma_plot.gene_col, barcode]).rename({barcode: ma_plot.lfc_col}),
                    adjp.select([ma_plot.gene_col, barcode]).rename({barcode: ma_plot.p_col}),
                ], how='align').drop_nulls()

                # filter away highly-expressing genes
                # df = df.filter(pl.col("means") < 4000)

                # insert foreground/background columns
                df = df.with_columns(
                    pl.lit(foreground).alias("Foreground"),
                    pl.lit(background).alias("Background"),
                )

                # insert significance cutoffs; p_cutoff is on the -log10 scale
                df = df.with_columns(
                    pl.when((-1 * pl.col(ma_plot.p_col).log10()).gt(p_cutoff))
                    .then(
                        pl.when(pl.col(ma_plot.lfc_col).le(-1 * es_cutoff))
                            .then(pl.lit("down-regulated"))
                        .when(pl.col(ma_plot.lfc_col).ge(es_cutoff))
                            .then(pl.lit("up-regulated"))
                        .otherwise(pl.lit("not significant"))
                    )
                    .otherwise(pl.lit("not significant"))
                    .alias("Category")
                )

                # cast float64 to float32
                df = df.cast({pl.Float64: pl.Float32})

                # serialize data to pass onto next callback
                serialized_df = serialize_lazyframe(df)
                return serialized_df

            # The MA figure follows the same split pattern as the DEG volcano:
            #   make_ma_plot   -> full (re)build when the data or colors change.
            #   patch_ma_plot  -> Patch for theme / gene / pathway changes.
            # Highlight slots (shared helpers): data[-2] pathway, data[-1] gene,
            # annotations[-1] gene label. MA uses mean_col (x) and lfc_col (y).
            @callback(
                Output(ma_plot.id, 'figure'),
                Input("ma-df-store", 'data'),
                Input("backgroundColor", "data"),
                Input("foregroundColor", "data"),
                State("es-cutoff-store", "data"),
                State("gene-selection-store", "data"),
                State("pathway-gene-store", "data"),
                State("pathway-selection-store", "data"),
                State("toggle-dark-mode", "value"),
                prevent_initial_call=True
            )
            def make_ma_plot(df, background_color, foreground_color, es_cutoff, gene, pathway_gene_store, pathway, light):
                """Full (re)build of the MA figure."""

                # import data
                if df is None:
                    return no_update
                df = deserialize_lazyframe(df).collect()
                color_map = point_colors(background_color, foreground_color)

                # create plot
                fig = ma_plot.plot(
                    data_frame = df,
                    es_cutoff=es_cutoff,
                    template="plotly_white" if light else "plotly_dark",
                    custom_data=[
                        ma_plot.gene_col,
                        ma_plot.mean_col,
                        ma_plot.lfc_col
                    ],
                    color_map=color_map,
                )

                left_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=foreground_color, text=df["Foreground"][0])
                right_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=background_color, text=df["Background"][0])
                fig.add_annotation(text=left_annotation_text, showarrow=False, x=1, y=1.05, xanchor='right', yanchor='top', xref='paper', yref='paper', font=dict(size=16))
                fig.add_annotation(text=right_annotation_text, showarrow=False, x=1, y=0, xanchor='right', yanchor='bottom', xref='paper', yref='paper', font=dict(size=16))

                add_gene_pathway_slots(fig)
                write_gene_pathway_figure(
                    fig,
                    pathway_highlight_fields(df, ma_plot, pathway, pathway_gene_store, ma_plot.mean_col, ma_plot.lfc_col, color_map),
                    gene_highlight_fields(df, ma_plot, gene, ma_plot.mean_col, ma_plot.lfc_col, color_map),
                    gene,
                    missing_warning=False,
                )

                return fig

            @callback(
                Output(ma_plot.id, 'figure', allow_duplicate=True),
                Input("toggle-dark-mode", "value"),
                Input("gene-selection-store", "data"),
                Input("pathway-gene-store", "data"),
                Input("pathway-selection-store", "data"),
                State("ma-df-store", 'data'),
                State("backgroundColor", "data"),
                State("foregroundColor", "data"),
                prevent_initial_call=True
            )
            def patch_ma_plot(light, gene, pathway_gene_store, pathway, df, background_color, foreground_color):
                """Lightweight Patch for theme / gene / pathway changes on the MA plot."""

                patched = Patch()
                patched['layout']['template'] = pio.templates["plotly_white" if light else "plotly_dark"]

                # nothing to highlight until the base figure exists.
                if df is None:
                    return patched

                df = deserialize_lazyframe(df).collect()
                color_map = point_colors(background_color, foreground_color)

                write_gene_pathway_patch(
                    patched,
                    pathway_highlight_fields(df, ma_plot, pathway, pathway_gene_store, ma_plot.mean_col, ma_plot.lfc_col, color_map),
                    gene_highlight_fields(df, ma_plot, gene, ma_plot.mean_col, ma_plot.lfc_col, color_map),
                    gene,
                    missing_warning=False,
                )

                return patched

        if components.get("boxplot_pb"):

            boxplot_pb = components["boxplot_pb"]
            
            bulk_label = config["adex"].preprocess.pseudobulk.bulk_label
            import plotly.express as px

            @callback(
                Output(boxplot_pb.id, "figure"),
                Input("pb-df-store", "data"),
                Input("gene-selection-store", "data"),
                Input("toggle-dark-mode", "value"),
                prevent_initial_call=True
            )
            def plot_pb(df, gene, light):

                # import data
                df = deserialize_lazyframe(df).collect()

                # create title
                gene=df['Gene'].unique()[0]
                plot_title=f"Selected Gene: <b>{gene}</b>"

                # define templates
                template="plotly_white" if light else "plotly_dark"

                fig = px.violin(
                    data_frame=df,
                    y="Expression",
                    points='all',
                    box=True,
                    hover_data=df.columns,
                    title=plot_title,
                    template=template
                )
                
                # additional styling
                fig.update_layout(
                    clickmode = 'event',
                    font_family='Roboto Condensed',
                    font_size=14,

                    autosize = True,

                    xaxis=dict(title_standoff=10),
                    yaxis=dict(title_standoff=25),

                    template = template,
                    showlegend=False
                )

                return fig

            @callback(
                Output("pb_df_grid", "rowData"),
                Output("pb_df_grid", "columnDefs"),
                Output("pb_df_grid", "className"),
                Output("pb_df_grid", "getRowStyle"),
                Output("pb_df_grid", "scrollTo"),
                Input("pb-df-store", "data"),
                Input("barcode", "data"),
                Input("toggle-dark-mode", "value"),
                Input("tertiary-tabs", "active_tab"),
                prevent_initial_call=True
            )
            def pb_df_grid_callback(
                df,
                barcode,
                light,
                active_tab
            ):

                # import data
                df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

                # define all column fields
                fields = make_ag_grid_column_filters(df, exclude="barcodes")

                # no update if barcode is not formed well
                if barcode is None:
                    return no_update

                # table theme
                className = "ag-theme-alpine" if light else "ag-theme-alpine-dark"

                # make row style
                row_style = None

                # adjust tbl scroll
                scroll_index = None

                # trigger callback if active tab
                if active_tab == "Pseudo-Bulk Table":
                    return df.collect().to_dicts(), fields, className, row_style, scroll_index

                # return tbl properties
                return df.collect().to_dicts(), fields, className, row_style, scroll_index

        # establish callbacks for gsea pathway analysis
        if components.get("volcano_enrichment"):

            # define data-getting properties
            volcano_enrichment = components["volcano_enrichment"]
            enrichment_source_col = config["adex"]["preprocess"]["enrichment"]["columns"]["source_col"]
            enrichment_pathway_col = config["adex"]["preprocess"]["enrichment"]["columns"]["pathway_col"]
            enrichment_leading_edge_col = config["adex"]["preprocess"]["enrichment"]["columns"]["leading_edge_col"]

            # if differential analysis was originally performed on gene IDs and not symbols,
            # then convert from pathway: [gene symbols] (originally from gseapy.get_library function) to pathway: [gene IDs]
            gene_annotation_type = components["gene-annotation-type"].data
            species = components["species"].data

            # empty mapping leaves symbols unchanged
            gene_symbol_id_mapping = {}

            if gene_annotation_type != "symbol":
                gene_alias_column_mapping = {
                    "ensembl": "Ensembl",
                    "entrez": "Entrez"
                }
                gene_alias_file = os.path.join(config.dict["adex"]["preprocess"].get("outdir", ".adex"), "databases", f"{species}-gene-aliases.parquet")
                gene_alias_col = gene_alias_column_mapping[gene_annotation_type]

                # multiple IDs are ";"-joined in one cell; keep the first
                gene_symbol_id_mapping = dict(
                    pl.scan_parquet(gene_alias_file)
                    .select(
                        pl.col("Symbol"),
                        pl.col(gene_alias_col).str.split(";").list.first().alias(gene_alias_col),
                    )
                    .drop_nulls()
                    .unique(subset="Symbol", keep="first", maintain_order=True)
                    .collect()
                    .iter_rows()
                )

            def to_gene_ids(genes: str | None) -> list[str]:
                """Split ';'-joined pathway members and convert symbols to IDs; unmapped values pass through."""
                if not genes:
                    return []
                return [gene_symbol_id_mapping.get(gene, gene) for gene in genes.split(";")]

            # allow pathway source dropdown to change the pathway options
            @callback(
                Output("dropdown_pathway", "options"),
                Output("pathway-gene-store", "data"),
                Input("dropdown_pathway_source", "value"),
                Input("pathway_gene_set_radio", "value"),
                Input("barcode", "data"),
            )
            def update_pathway_options_given_pathway_source(source, pathway_gene_set_radio, barcode):
                """
                List the pathways for the selected source and comparison, and map each
                pathway to its gene members, e.g. {"HALLMARK_ADIPOGENESIS": ["ADD1", "AIFM3", ...]}.
                Members are the full pathway or its leading edge, per the radio selection.
                """

                gene_col = "Pathway Genes" if pathway_gene_set_radio == "Pathway Genes" else enrichment_leading_edge_col

                rows = pl.scan_parquet(output_files(config)["enrichment"]["results"]).filter(
                    pl.col("barcode") == barcode,
                    pl.col(enrichment_source_col) == source
                ).select(enrichment_pathway_col, gene_col).collect().iter_rows()

                pathway_gene_dict = {pathway: to_gene_ids(genes) for pathway, genes in rows}

                pathway_gene_serialized = b64encode(dumps(pathway_gene_dict).encode('utf-8')).decode('utf-8')

                return sorted(pathway_gene_dict), pathway_gene_serialized

            @callback(
                Output("gsea-df-store", 'data'),
                Input("dropdown_pathway_source", "value"),
                Input("covariate-labels", "data"),
                Input("covariate-values", "data"),
                Input("barcode", "data"),
                prevent_initial_call=True
            )
            def build_volcano_enrichment_df_pq(
                source,
                labels,
                values,
                barcode
            ):

                if barcode is None:
                    return no_update

                # adex-preprocess always writes enrichment results as parquet
                file_type = "parquet"

                results_file = output_files(config)["enrichment"]["results"]

                p_cutoff = config.dict["adex"]["preprocess"]["enrichment"]["adjp_cutoff"]
                es_cutoff = config.dict["adex"]["preprocess"]["enrichment"]["nes_cutoff"]

                if file_type == "parquet":

                    # define input columns to read
                    df_columns = [volcano_enrichment.lfc_col, volcano_enrichment.p_col, enrichment_pathway_col, enrichment_source_col, "barcode"]

                    # import gsea results
                    df = pl.scan_parquet(results_file).select(
                        df_columns
                    ).filter(
                        pl.col("barcode") == barcode,
                        pl.col(enrichment_source_col) == source
                    )
                    if df.head(1).collect().is_empty():
                        return None

                    # assume pval needs negative log2 normalization
                    df = df.with_columns(
                        (-1 * pl.col(volcano_enrichment.p_col).log(2)).alias( volcano_enrichment.nlp_col )
                    )

                    # label genes as up or down regulated
                    df = df.with_columns(
                        pl.when(pl.col(volcano_enrichment.nlp_col).gt(p_cutoff))
                        .then(
                            pl.when(pl.col(volcano_enrichment.lfc_col).lt(-1 * es_cutoff))
                                .then(pl.lit("down-regulated"))
                            .when(pl.col(volcano_enrichment.lfc_col).gt(es_cutoff))
                                .then(pl.lit("up-regulated"))
                            .otherwise(pl.lit("not significant"))
                        )
                        .otherwise(pl.lit("not significant"))
                        .alias("Category")
                    )

                    # cast float64 to float32
                    df = df.cast({pl.Float64: pl.Float32})

                    # return the dataframe
                    return serialize_lazyframe(df)

            # GSEA figure split: full rebuild on data or color change (which also covers
            # covariate changes, since gsea-df-store rebuilds per covariate);
            # Patch for theme / pathway-point selection. Single labeled-point
            # highlight slot: data[-1] point, annotations[-1] arrow label.
            @callback(
                Output(volcano_enrichment.id, 'figure'),
                Input('gsea-df-store', 'data'),
                Input('backgroundColor', 'data'),
                Input('foregroundColor', 'data'),
                State('toggle-dark-mode', 'value'),
                State('pathway-selection-store', 'data'),
                State('covariate-values', 'data'),
                prevent_initial_call=True
            )
            def plot_volcano_enrichment(
                df,
                background_color,
                foreground_color,
                light,
                pathway_selection_store,
                covariates
            ):
                """Full (re)build of the GSEA figure."""

                if df is None:
                    template = "plotly_white" if light else "plotly_dark"
                    fig = scatter(data_frame=pl.DataFrame({}), template=template)
                    fig.add_annotation(
                        x=0.5,
                        y=0.5,
                        xref='paper',
                        yref='paper',
                        text="No GSEA results available for this set of conditions.",
                        showarrow=False,
                        font=dict(size=18)
                    )
                    return fig

                # import data
                df = deserialize_lazyframe(df).collect()
                if covariates is None:
                    return no_update
                foreground = covariates[0]
                background = covariates[1]
                color_map = point_colors(background_color, foreground_color)

                # plot figure
                fig = volcano_enrichment.plot(
                    df,
                    template="plotly_white" if light else "plotly_dark",
                    custom_data=[enrichment_pathway_col, volcano_enrichment.p_col],
                    color_map=color_map,
                )

                fig.update_traces(
                    hovertemplate=
                    '<b> ' + "%{customdata[0]}" + '</b><br>' +
                    "<br>" +
                    f"{volcano_enrichment.p_col} = " + "%{customdata[1]:.2e}<br>" +
                    f"{volcano_enrichment.nlp_col} = " + "%{y:.2f}<br>" +
                    f"{volcano_enrichment.lfc_col} = " + "%{x:.3f}<br>" +
                    "<extra></extra>"
                )

                left_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=foreground_color, text=foreground)
                right_annotation_text = "Higher in <span style='color:{color}'>{text}</span>".format(color=background_color, text=background)
                fig.add_annotation(text=left_annotation_text, showarrow=False, x=1, y=1.05, xanchor='right', yanchor='top', xref='paper', yref='paper', font=dict(size=16))
                fig.add_annotation(text=right_annotation_text, showarrow=False, x=0, y=1.05, xanchor='left', yanchor='top', xref='paper', yref='paper', font=dict(size=16))

                add_labeled_point_slot(fig)
                write_labeled_point_figure(
                    fig,
                    labeled_point_fields(
                        df, enrichment_pathway_col, pathway_selection_store,
                        volcano_enrichment.lfc_col, volcano_enrichment.nlp_col, color_map,
                    ),
                    set_title=True,
                )

                return fig

            @callback(
                Output(volcano_enrichment.id, 'figure', allow_duplicate=True),
                Input('toggle-dark-mode', 'value'),
                Input('pathway-selection-store', 'data'),
                State('gsea-df-store', 'data'),
                State('backgroundColor', 'data'),
                State('foregroundColor', 'data'),
                prevent_initial_call=True
            )
            def patch_volcano_enrichment(light, pathway_selection_store, df, background_color, foreground_color):
                """Lightweight Patch for theme / pathway-point selection on the GSEA plot."""

                patched = Patch()
                patched['layout']['template'] = pio.templates["plotly_white" if light else "plotly_dark"]

                # df None -> the "no results" placeholder figure has no slots.
                if df is None:
                    return patched

                df = deserialize_lazyframe(df).collect()

                write_labeled_point_patch(
                    patched,
                    labeled_point_fields(
                        df, enrichment_pathway_col, pathway_selection_store,
                        volcano_enrichment.lfc_col, volcano_enrichment.nlp_col, point_colors(background_color, foreground_color),
                    ),
                    set_title=True,
                )

                return patched

            # GSEA AgGrid Table
            @callback(
                Output("gsea_df_grid", "rowData"),
                Output("gsea_df_grid", "columnDefs"),
                Output("gsea_df_grid", "className"),
                Output("gsea_df_grid", "getRowStyle"),
                Output("gsea_df_grid", "scrollTo"),
                Input("gsea-df-store", "data"),
                Input("pathway-selection-store", "data"),
                Input("toggle-dark-mode", "value"),
                Input("tertiary-tabs", "active_tab"),
                Input("gsea_df_grid", "columnState"),
                Input("gsea_df_grid", "filterModel"),
                prevent_initial_call=True
            )
            def gsea_df_grid_callback(
                df,
                pathway,
                light,
                active_tab,
                column_state,
                filter_model
            ):

                # table theme
                className = "ag-theme-alpine" if light else "ag-theme-alpine-dark"

                if df is None:
                    return [], [], className, None, None

                # import data
                df = pl.LazyFrame.deserialize(BytesIO(b64decode(df)))

                # clean data
                df = df.sort(enrichment_pathway_col).filter(
                    pl.col(enrichment_pathway_col).is_not_null()
                )

                if pathway is None:
                    scroll_index = None
                    row_style = None
                else:
                    # filter for feature
                    filtered_df = df.with_row_index().filter(
                        pl.col(enrichment_pathway_col) == pathway
                    ).collect()

                    if filtered_df.is_empty():
                        scroll_index = None
                        row_style = None
                    else:

                        # make scroll index
                        data_row = df.filter(
                            pl.col(enrichment_pathway_col) == pathway
                        )

                        scroll_index = {
                            'data': data_row.collect().to_dicts()[0],
                            'rowPosition': 'middle'
                        }

                        # make row style
                        row_style = {
                            "styleConditions": [{
                                "condition": f"params.data[{dumps(enrichment_pathway_col)}] === {dumps(pathway)}",
                                "style": {"backgroundColor": "rgba(25, 118, 210, 0.40)"}
                            }]
                        }

                # sort and define all column fields
                df = df.select(
                    [enrichment_pathway_col, pl.all().exclude(enrichment_pathway_col)]
                )

                fields = make_ag_grid_column_filters(df, exclude=["barcode"])

                # trigger callback if active tab
                if active_tab == "Pathway Table":
                    return df.collect().to_dicts(), fields, className, row_style, scroll_index

                # return tbl properties
                return df.collect().to_dicts(), fields, className, row_style, scroll_index

            pathway_selection_mediator = PathwaySelectionMediator()
            pathway_selection_mediator.mediate(
                gsea_plot=volcano_enrichment,
                dropdown_covariates=components["dropdown_covariates"],
                dropdown_pathway=components["dropdown_pathway"],
                pathway_col=enrichment_pathway_col,
            )

        if config["adex"].data.differential.specifications.deg_by_covariates:

            deg_by_covariates_plot = components["deg_by_covariates_plot"]
            deg_by_covariates_modal = components["deg_by_covariates_modal"]
            deg_by_covariates_button = components["deg_by_covariates_button"]

            # turn on modal given a click of corresponding button
            @callback(
                Output(deg_by_covariates_modal.id, 'is_open'),
                Input(deg_by_covariates_button.id, 'n_clicks'),
                prevent_initial_call=True
            )
            def show_gex_by_all_conditions(button):
                if button:
                    return True
                return False

            # make the plot
            # This plot's data store rebuilds on gene AND covariate changes, so
            # every highlight-affecting input already triggers a full rebuild.
            # Only the theme toggle is patchable; color changes rebuild the plot.
            @callback(
                Output(deg_by_covariates_plot.id, "figure"),
                Input("deg-by-covariates-df-store", "data"),
                Input("backgroundColor", "data"),
                Input("foregroundColor", "data"),
                State("toggle-dark-mode", "value"),
                State("gene-selection-store", "data"),
                State("covariate-labels", "data"),
                State("covariate-values", "data"),
                prevent_initial_call=True
            )
            def plot_deg_by_covariates_plot(df, background_color, foreground_color, light, gene, labels, values):
                """Full (re)build on data or color change."""

                # import data
                if df is None:
                    return no_update
                df = deserialize_lazyframe(df).collect()
                color_map = point_colors(background_color, foreground_color)

                template = "plotly_white" if light else "plotly_dark"

                if gene is None:
                    gene="PDE4B"

                # return plot with error message if gene wasn't found.
                if df[deg_by_covariates_plot.nlp_col].is_null().all():
                    if df[deg_by_covariates_plot.lfc_col].is_null().all():
                        fig = scatter(data_frame=pl.DataFrame({}), template=template)
                        fig.add_annotation(
                            x=0.50,
                            y=0.25,
                            xref='x domain',
                            yref='y domain',
                            text=f"Gene expression results for {gene} could not <br>be found across experimental conditions.",
                            font=dict(
                                size=18,
                                weight="bold"
                            ),
                            showarrow=False
                        )
                        return fig

                fig = deg_by_covariates_plot.plot(
                    data_frame=df,
                    template=template,
                    custom_data=["Label"],
                    color_map=color_map,
                )

                fig.update_traces(
                    hovertemplate=
                        '<b>%{customdata[0]}</b>' + '<br><br>' +
                        f"{deg_by_covariates_plot.nlp_col} = " + "%{y:.2f}<br>" +
                        f"{deg_by_covariates_plot.lfc_col} = " + "%{x:.3f}<br>" +
                        '<extra></extra>'
                )

                # annotate the current/selected covariate values
                if values:
                    values = [ i for i in values if "censor" not in i.lower() ]
                    highlight_point_with_label(
                        df = df,
                        fig = fig,
                        feature_col="Label",
                        feature_value=": ".join(values),
                        x_col=deg_by_covariates_plot.lfc_col,
                        y_col=deg_by_covariates_plot.nlp_col,
                        color_map=color_map,
                        title=True
                    )
                
                # add gene expression direction labels
                fig.add_annotation(text=f'{gene} higher in Foreground', showarrow=False, x=1, y=1.05, xanchor='right', yanchor='top', xref='paper', yref='paper', font=dict(size=16))
                fig.add_annotation(text=f'{gene} higher in Background', showarrow=False, x=0, y=1.05, xanchor='left', yanchor='top', xref='paper', yref='paper', font=dict(size=16))

                fig.update_layout(
                    title={
                        'subtitle': {
                            'text': f'Selected gene: <b>{gene}</b>',
                            'font': {'color': 'gray'}
                        },
                    },
                    margin={
                        't': 100
                    }
                )

                return fig

            @callback(
                Output(deg_by_covariates_plot.id, "figure", allow_duplicate=True),
                Input("toggle-dark-mode", "value"),
                prevent_initial_call=True
            )
            def patch_deg_by_covariates_theme(light):
                """Theme-only Patch (all other inputs rebuild the data store)."""
                return patch_figure_theme(light)

            # allow click to change dropdown covariates. Acts like a mediator!
            @callback(
                [Output(comp.id, "value", allow_duplicate=True) for comp in components["dropdown_covariates"]],
                State("covariate-values", "data"),
                Input(deg_by_covariates_plot.id, "clickData"),
                prevent_initial_call=True
            )
            def deg_by_covariates_mediate(values, click):
                if click:
                    covariates = click["points"][0]["customdata"][0].split(": ")
                    # covariates.extend([values[-1]])
                    return covariates

        if config["adex"].data.differential.specifications.summaries_plot.make:

            deg_summaries_plot = components["deg_summaries_plot"]
            deg_summaries_modal = components["deg_summaries_modal"]
            deg_summaries_button = components["deg_summaries_button"]
            deg_summaries_store = components["deg-summaries-store"]

            @callback(
                Output(deg_summaries_modal.id, 'is_open'),
                Input(deg_summaries_button.id, 'n_clicks'),
                prevent_initial_call=True
            )
            def show_deg_summaries_modal(button):
                if button:
                    return True
                return False

            @callback(
                Output("deg-summaries-store", "data"),
                Input("covariate-values", "data"),
                Input("covariate-labels", "data"),
                Input("barcode", "data"),
                prevent_initial_call=True
            )
            def generate_deg_summaries_df(values, labels, barcode):

                if barcode is None:
                    return no_update

                # load data
                df = pl.scan_parquet(output_files(config)["differential"]["summaries"])

                # get DF using covariates that don't vary like cytokine or treatment.
                for covariate in deg_summaries_plot.const_covariates:

                    # find corresponding value of the covariate we want to make constant
                    v = values[labels.index(covariate)]

                    df = df.filter(pl.col(covariate) == v)

                # sort by Order
                df = df.sort("Order")

                df = df.cast({pl.UInt32: pl.Int32})

                # return data
                serialized_df = serialize_lazyframe(df)

                return serialized_df

            @callback(
                Output(deg_summaries_plot.id, "figure"),
                Input(deg_summaries_store.id, "data"),
                Input("covariate-values", "data"),
                Input("covariate-labels", "data"),
                Input("toggle-dark-mode", "value"),
                prevent_initial_call=True
            )
            def make_deg_summaries_plot(df, values, labels, light):

                # import data
                df = deserialize_lazyframe(df).collect()

                # define templates
                template="plotly_white" if light else "plotly_dark"

                # split df into up and down regulated genes
                up_df = df.select(
                    labels + ["N Up", "Color"]
                )

                dn_df = df.select(
                    labels + ["N Down", "Color"]
                )

                # set down regulated gene colors to half opacity
                dn_df = dn_df.with_columns(
                    pl.col("Color").map_elements(
                        hex_to_rgba, return_dtype=pl.String
                    ).alias("Color")
                )

                # plot up-regulated genes first
                fig = go.Figure(
                    data= [
                        go.Bar(
                            x=up_df[deg_summaries_plot.vary_covariate[0]],
                            y=up_df["N Up"],
                            marker_color=df["Color"],
                            text=up_df["N Up"],
                            textposition="outside",
                            hovertemplate='%{x}' + '<extra></extra>'
                        )
                    ]
                )

                # then add down-regulated genes
                fig.add_trace(
                    go.Bar(
                        x=dn_df[deg_summaries_plot.vary_covariate[0]],
                        y=-1*dn_df["N Down"],
                        marker_color=dn_df["Color"],
                        text=dn_df["N Down"],
                        textposition="outside",
                        hovertemplate='%{x}' + '<extra></extra>'
                    )
                )

                fig.update_traces(
                    hoverlabel = {
                        'align': 'left',
                        'bordercolor': 'rgb(0,0,0,0)',
                        'font': {
                            'color': 'white',
                            'size': 16,
                            'weight': 600,
                            'family': 'Roboto Condensed'
                        }
                    }
                )

                # add up and down-regulated genes label
                fig.add_annotation(
                    text=f"Higher in Foreground",
                    xref="paper",
                    yref="paper",
                    x=0.5,
                    y=1,
                    xanchor="center",
                    yanchor="top",
                    showarrow=False,
                    font=dict(
                        size=16
                    )
                )

                fig.add_annotation(
                    text="Higher in Background",
                    xref="paper",
                    yref="paper",
                    x=0.5,
                    y=0,
                    xanchor="center",
                    yanchor="bottom",
                    showarrow=False,
                    font=dict(
                        size=16
                    )
                )

                fig.update_xaxes(
                    tickangle=-45,
                    automargin=True
                )

                fig.update_yaxes(
                    automargin=True
                )

                fig.update_layout(
                    barmode="relative",
                    hoverlabel=dict(bordercolor="rgb(0,0,0,0)"),
                    clickmode = 'event',
                    autosize=True,

                    margin=dict(t=0,b=0,l=0,r=0),

                    font_family='Roboto Condensed',
                    font_size=14,

                    template = template,
                    showlegend=False
                )

                return fig

            # the following callback also acts like a mediator.
            @callback(
                [Output(comp.id, "value", allow_duplicate=True) for comp in components["dropdown_covariates"]],
                State("covariate-values", "data"),
                Input(deg_summaries_plot.id, "clickData"),
                prevent_initial_call=True
            )
            def DegSummariesCovariatesMediator(values, click):
                if click:
                    values[1] = click['points'][0]['label']
                    return values

    # create callbacks for the layout
    create_layout_callbacks()

    # create callbacks for minimal deg functionality
    create_minimal_deg_callbacks(components=components)

    # create callbacks for optional deg functionality
    create_optional_deg_callbacks(config, components=components)

    return None
