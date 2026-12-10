"""
Shared functions across different data apps.
"""
import argparse
from os import PathLike
from json import loads
from textwrap import wrap
from base64 import b64encode, b64decode
from io import BytesIO

from dash import dcc, Patch

import polars as pl

import plotly.graph_objects as go
import plotly.io as pio
from plotly.graph_objects import Figure

def setup_argparse():
    argparse_help = """
ADEX provides reusable Dash components to help build applications that can be
configured for multiple datasets with a JSON file.
    """

    parser = argparse.ArgumentParser(
        description=argparse_help,
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument("-c", "--config", required=False, help="Path to an ADEX-compatible configuration file in JSON format.")
    parser.add_argument("-s", "--schema", required=False, help="Path to a JSON schema file to validate the above configuration file.")
    parser = parser.parse_args()

    return parser

def highlight_selected_gene(
        df: pl.DataFrame,
        fig: Figure,
        feature: str,
        gene: str,
        x_col: str,
        y_col: str,
        color_map: dict,
        title: str | None = None
    ) -> Figure:
    """
    Given a gene, create a new trace with a black border and text annotation above new point.
    Used for the following classes:
        * VolcanoPlot
        * MAPlot
    
    """

    # subset dataframe to selected gene
    gene_df=df.filter(pl.col(feature)==gene)

    if gene_df.shape[0] == 0:
        return fig

    # identify point color based on label
    gene_regulation_direction=color_map[gene_df["Category"][0]]

    # selected point information
    x=gene_df[x_col]
    y=gene_df[y_col]
    text=gene_df[feature][0]

    # add highlighted point
    fig.add_trace(
        go.Scattergl(
            x=x,
            y=y,
            mode="markers",
            marker_size=12,
            marker_color=gene_regulation_direction,
            marker_line_width=2,
            showlegend=False
        )
    )

    # add text above selected point
    fig.add_annotation(
        x=x[0],
        y=y[0],
        xref='x',
        yref='y',
        text=text,
        font=dict(
            size=20,
            weight="bold"
        ),
        yshift=20,
        showarrow=False
    )

    fig.update_layout(
        title=dict(text=f"Selected Gene: <b>{gene}</b>")
    )

    return fig

def highlight_gene_members(
        df: pl.DataFrame,
        fig: Figure,
        feature: str,
        genes: str,
        x_col: str,
        y_col: str,
        color_map: dict
    ) -> Figure:
    """
    Subset a dataframe given a list of genes, then highlight the points with a purple border.
    Used for the following classes:
        * VolcanoPlot
        * MAPlot

    """

    # filter df for gene members in a pathway. often a df with multiple rows.
    filtered_df = df.filter(pl.col(feature).is_in(genes))

    # return original figure if filtered df is empty
    if filtered_df.shape[0] == 0:
        return fig

    # define color of points
    marker_colors=[color_map[i] for i in filtered_df["Category"]]

    # modify figure
    fig.add_traces(
        go.Scattergl(
            x=filtered_df[x_col],
            y=filtered_df[y_col],
            marker_color=marker_colors,
            mode="markers",
            marker_size=12,
            marker_line_width=2,
            marker_line_color="#8b1ac4",
            marker_opacity=0.9,
            showlegend=False
        )
    )

    return fig

def highlight_point_with_label(
        df: pl.DataFrame,
        fig: Figure,
        feature_col: str,
        feature_value: str,
        x_col: str,
        y_col: str,
        color_map: dict,
        title = True,
        **kwargs
    ) -> Figure:
    """
    Annotate a point via an arrow and a text label that can wrap newlines if the label is too long.
    This is accomplished by providing a DF, subset by column feature_col that matches feature_value.
    Used for the following classes:
        * VolcanoPlot (GSEA)
        * VolcanoPlot (GEX by all conditions)

    """

    # prepare function call
    filtered_df = df.filter(pl.col(feature_col) == feature_value)

    # raise error message if empty df
    if filtered_df.shape[0] == 0:
        fig.layout.title = f"Results for <b>{feature_value}</b> are unavailable"
        return fig

    # skip action if no coordinates provided or any null values
    if filtered_df.select([x_col,  y_col]).drop_nulls().shape[0] == 0:
        fig.layout.title = f"Warning: no gene expression in <b>{feature_value}</b>"
        return fig

    # add highlighted point
    fig.add_trace(
        go.Scattergl(
            x=filtered_df[x_col],
            y=filtered_df[y_col],
            mode="markers",
            marker_size=12,
            marker_color=color_map[filtered_df["Category"][0]],
            marker_line_width=2,
            showlegend=False
        )
    )

    # arrow and text label
    feature_label=feature_value
    in_plot_label=feature_label
    yshift=20

    # wrap feature_label if too long
    if len(feature_value) > 40:
        in_plot_label = "<br>".join(wrap(feature_label, width=40))
        yshift=yshift*in_plot_label.count("<br>")

    fig.add_annotation(
        x=filtered_df[x_col][0],
        y=filtered_df[y_col][0],
        xref='x',
        yref='y',
        text=in_plot_label,
        font=dict(
            size=20,
            weight="bold"
        ),
        xshift=-1,
        yshift=7,

        showarrow=True,
        arrowhead=2,
        arrowwidth=2,
        ax=-10 if filtered_df[x_col][0] > 0 else 10,
        ay=-40,

        **kwargs
    )

    # wrap plot title with selected pathway
    if title is False:
        fig.update_layout(
            title=dict(text="")
        )
    else:
        if len(feature_label) > 50:
            title = "<br>".join(wrap(feature_label, width=50))

        fig.update_layout(
            title=dict(
                text=f"Selected Feature: <b>{feature_label}</b>")
            )

    return fig

def hex_to_rgba(hex_color, alpha=0.5) -> str:
    """
    Converts a hexadecimal color code to an RGBA string.

    Args:
        hex_color (str): The hexadecimal color code (e.g., '#FFFFFF', 'FFFFFF').
        alpha (float, optional): The alpha transparency value (0.0 to 1.0). Defaults to 0.5.

    Returns:
        str: The RGBA color string (e.g., 'rgba(255, 255, 255, 0.5)').
    """
    hex_color = hex_color.lstrip('#')  # Remove '#' if present

    # Ensure the hex color is 6 characters long (RRGGBB)
    if len(hex_color) == 3:
        hex_color = ''.join([c*2 for c in hex_color])
    elif len(hex_color) != 6:
        raise ValueError("Invalid hex color format. Must be 3 or 6 characters.")

    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    return f'rgba({r}, {g}, {b}, {alpha})'

def load_markdown(markdown_file: PathLike) -> dcc.Markdown:
    """
    This function reads the contents of a markdown file and returns a Dash Markdown component.

    Consumed by the following classes: HelpPanel, StartupModal

    Parameters
    ----------
    markdown_file : PathLike
        Path to the markdown file containing help content.

    Returns
    -------
    dash.dcc.Markdown
        A Markdown component containing the file's content with MathJax enabled.
    """

    # load markdown file
    with open(markdown_file, "r", encoding="utf-8") as file:
        page_content = file.read()

    # Convert to Markdown component with MathJax and className
    markdown_content = dcc.Markdown(
        page_content,
        mathjax=True,
        link_target="_blank",
        className='markdown-body'
    )

    return markdown_content

def make_ag_grid_column_filters(
        df: pl.LazyFrame | pl.DataFrame,
        exclude: list[str] | None = None
    ):

    # collect column names and types whether source comes
    # from a polars lazyframe or dataframe
    if isinstance(df, pl.LazyFrame):
        dtypes = df.collect_schema().dtypes()
        columns = df.collect_schema().names()
    elif isinstance(df, pl.DataFrame):
        dtypes = df.dtypes
        columns = df.columns
    else:
        exit("ERROR: input dataframe is not a polars lazyframe or dataframe")

    fields = []

    for dtype, col in zip(dtypes, columns):

        if exclude is not None:
            if col in exclude:
                continue

        # default column behavior
        column_configs = {
            'field': col,
            'sortable': True,
            'flex': 1,
            "filterParams": {
                "buttons": ["apply", "reset", "clear"], # Include "apply"
                "closeOnApply": True # Optional: closes the filter popup on apply
                }
            }

        # string columns should have filters for text
        if dtype == pl.String:
            column_configs['filter'] = 'agTextColumnFilter'
            fields.append(column_configs)

        # float columns should have filters for numbers
        elif dtype == pl.Float32:

            column_configs['filter'] = 'agNumberColumnFilter'

            # additionally, float columns with pvalues should use scientific notation with 3 sig figs,
            # unless the column is log or natural log transformed...
            # otherwise for any float column, display results with 4 sig figs
            column_name = col.lower()
            if "pval" in column_name or "adj" in column_name:
                if "log" in column_name or "ln" in column_name:
                    column_configs["valueFormatter"] = {
                        "function": """d3.format(",.4f")(params.value)"""
                    }
                else:
                    column_configs["valueFormatter"] = {
                        "function": """d3.format(",.4e")(params.value)"""
                    }
            else:
                column_configs["valueFormatter"] = {
                    "function": """d3.format(",.4f")(params.value)"""
                }

            fields.append(column_configs)

    return fields

def serialize_lazyframe(lazy_frame: pl.LazyFrame) -> str:
    """
    Given a lazyframe, turn it into a serializable string to be passed between callbacks.
    """
    return b64encode(lazy_frame.serialize()).decode('utf-8')

def deserialize_lazyframe(string: str) -> pl.LazyFrame:
    """
    Given a string, turn it into a lazyframe to be passed between callbacks.
    """
    return pl.LazyFrame.deserialize(BytesIO(b64decode(string)))

def patch_figure_theme(light: bool) -> Patch:

    template = "plotly_white" if light else "plotly_dark"

    fig = Patch()
    fig['layout']['template'] = pio.templates[template]
    return fig

# -----------------------------------------------------------------------------
# Patchable highlight helpers
#
# These support figures that are built once (full plot) and then updated with
# dash.Patch instead of being regenerated. The highlight traces / annotations
# are appended LAST so they render on top and so their NEGATIVE indices stay
# stable regardless of how many base "Category" traces the scatter produced.
#
# Two highlight shapes are supported:
#   * gene + pathway-member highlight (VolcanoPlot DEG, MAPlot)
#       data[-2]              -> pathway-member highlight trace
#       data[-1]              -> selected-gene highlight trace
#       layout.annotations[-1] -> selected-gene text label
#   * single labeled point (GSEA pathway point, covariate condition point)
#       data[-1]              -> highlight point trace
#       layout.annotations[-1] -> arrow text label
#
# For every plot:
#   base callback  -> build figure, add_*_slots(fig), write_*_figure(fig, ...)
#   patch callback -> Patch(); write_*_patch(patched, ...)  (+ theme template)
# -----------------------------------------------------------------------------

def gene_highlight_fields(df, plot, gene, x_col, y_col, color_map=None):
    """Fields for the selected-gene highlight. Returns {'missing': True} if the
    gene is absent from df, or None when no gene is selected."""
    if gene is None:
        return None
    gene_df = df.filter(pl.col(plot.gene_col) == gene)
    if gene_df.height == 0:
        return {"missing": True}
    return {
        "x": gene_df[x_col].to_list(),
        "y": gene_df[y_col].to_list(),
        "color": (plot.point_colors if color_map is None else color_map)[gene_df["Category"][0]],
    }

def pathway_highlight_fields(df, plot, pathway_selection, pathway_gene_store, x_col, y_col, color_map=None):
    """Fields for the pathway-member highlight, or None when nothing to show."""
    if pathway_selection is None or pathway_gene_store is None:
        return None
    store = loads(b64decode(pathway_gene_store.encode('utf-8')).decode('utf-8'))
    members = store[pathway_selection]
    filtered = df.filter(pl.col(plot.gene_col).is_in(members))
    if filtered.height == 0:
        return None
    return {
        "x": filtered[x_col].to_list(),
        "y": filtered[y_col].to_list(),
        "color": [(plot.point_colors if color_map is None else color_map)[c] for c in filtered["Category"]],
    }

def add_gene_pathway_slots(fig) -> None:
    """Append the gene + pathway-member highlight placeholders. Call AFTER the
    base figure (and its direction annotations) is built."""
    # selected-gene text label -> annotations[-1]
    fig.add_annotation(
        text="", x=0, y=0, xref='x', yref='y',
        font=dict(size=20, weight="bold"),
        yshift=20, showarrow=False, visible=False,
    )
    # pathway-member highlight -> data[-2]
    fig.add_trace(go.Scattergl(
        x=[], y=[], mode="markers", marker_size=12, marker_line_width=2,
        marker_line_color="#8b1ac4", marker_opacity=0.9,
        showlegend=False, visible=False,
    ))
    # selected-gene highlight -> data[-1]
    fig.add_trace(go.Scattergl(
        x=[], y=[], mode="markers", marker_size=12, marker_line_width=2,
        showlegend=False, visible=False,
    ))

def write_gene_pathway_figure(fig, pathway_fields, gene_fields, gene, missing_warning=False) -> None:
    """Populate the gene + pathway highlight slots on a freshly built figure."""
    if pathway_fields is not None:
        fig.data[-2].x = pathway_fields["x"]
        fig.data[-2].y = pathway_fields["y"]
        fig.data[-2].marker.color = pathway_fields["color"]
        fig.data[-2].visible = True

    if gene_fields is None:
        return
    if gene_fields.get("missing"):
        if missing_warning:
            fig.update_layout(title=f"Warning: <b>{gene}</b> is not expressed in these conditions")
        return

    fig.data[-1].x = gene_fields["x"]
    fig.data[-1].y = gene_fields["y"]
    fig.data[-1].marker.color = gene_fields["color"]
    fig.data[-1].visible = True
    ann = fig.layout.annotations[-1]
    ann.text = gene
    ann.x = gene_fields["x"][0]
    ann.y = gene_fields["y"][0]
    ann.visible = True
    fig.update_layout(title=f"Selected Gene: <b>{gene}</b>")

def write_gene_pathway_patch(patched, pathway_fields, gene_fields, gene, missing_warning=False) -> None:
    """Patch the gene + pathway highlight slots on an existing figure."""
    # pathway-member highlight -> trace [-2]
    if pathway_fields is not None:
        patched['data'][-2]['x'] = pathway_fields["x"]
        patched['data'][-2]['y'] = pathway_fields["y"]
        patched['data'][-2]['marker']['color'] = pathway_fields["color"]
        patched['data'][-2]['visible'] = True
    else:
        patched['data'][-2]['x'] = []
        patched['data'][-2]['y'] = []
        patched['data'][-2]['visible'] = False

    # selected-gene highlight -> trace [-1] + annotation [-1] + title
    if gene_fields is None:
        patched['data'][-1]['x'] = []
        patched['data'][-1]['y'] = []
        patched['data'][-1]['visible'] = False
        patched['layout']['annotations'][-1]['visible'] = False
        patched['layout']['title']['text'] = ""
    elif gene_fields.get("missing"):
        patched['data'][-1]['visible'] = False
        patched['layout']['annotations'][-1]['visible'] = False
        patched['layout']['title']['text'] = (
            f"Warning: <b>{gene}</b> is not expressed in these conditions" if missing_warning else ""
        )
    else:
        patched['data'][-1]['x'] = gene_fields["x"]
        patched['data'][-1]['y'] = gene_fields["y"]
        patched['data'][-1]['marker']['color'] = gene_fields["color"]
        patched['data'][-1]['visible'] = True
        patched['layout']['annotations'][-1]['text'] = gene
        patched['layout']['annotations'][-1]['x'] = gene_fields["x"][0]
        patched['layout']['annotations'][-1]['y'] = gene_fields["y"][0]
        patched['layout']['annotations'][-1]['visible'] = True
        patched['layout']['title']['text'] = f"Selected Gene: <b>{gene}</b>"

def labeled_point_fields(df, feature_col, feature_value, x_col, y_col, color_map):
    """Fields for a single annotated 'labeled point' highlight (GSEA pathway
    point, covariate condition point). Returns one of:
        None                                    -> nothing selected
        {"title": <msg>}                        -> point unavailable / no coords
        {"x","y","color","label","ax","title"}  -> highlight the point
    Mirrors highlight_point_with_label().
    """
    if feature_value is None:
        return None

    filtered = df.filter(pl.col(feature_col) == feature_value)
    if filtered.height == 0:
        return {"title": f"Results for <b>{feature_value}</b> are unavailable"}
    if filtered.select([x_col, y_col]).drop_nulls().height == 0:
        return {"title": f"Warning: no gene expression in <b>{feature_value}</b>"}

    x = filtered[x_col][0]
    y = filtered[y_col][0]

    # in-plot label, wrapped if long
    label = feature_value
    if len(feature_value) > 40:
        label = "<br>".join(wrap(feature_value, width=40))

    return {
        "x": x,
        "y": y,
        "color": color_map[filtered["Category"][0]],
        "label": label,
        "ax": -10 if x > 0 else 10,
        "title": f"Selected Feature: <b>{feature_value}</b>",
    }

def add_labeled_point_slot(fig) -> None:
    """Append the labeled-point highlight placeholders. Call AFTER the base
    figure (and its direction annotations) is built."""
    # arrow text label -> annotations[-1]
    fig.add_annotation(
        text="", x=0, y=0, xref='x', yref='y',
        font=dict(size=20, weight="bold"),
        xshift=-1, yshift=7,
        showarrow=True, arrowhead=2, arrowwidth=2, ax=-10, ay=-40,
        visible=False,
    )
    # highlight point -> data[-1]
    fig.add_trace(go.Scattergl(
        x=[], y=[], mode="markers", marker_size=12, marker_line_width=2,
        showlegend=False, visible=False,
    ))

def write_labeled_point_figure(fig, fields, set_title=True) -> None:
    """Populate the labeled-point highlight slot on a freshly built figure."""
    if fields is None:
        return
    if "label" not in fields:  # unavailable / no coords -> title message only
        if set_title:
            fig.update_layout(title=dict(text=fields["title"]))
        return
    fig.data[-1].x = [fields["x"]]
    fig.data[-1].y = [fields["y"]]
    fig.data[-1].marker.color = fields["color"]
    fig.data[-1].visible = True
    ann = fig.layout.annotations[-1]
    ann.text = fields["label"]
    ann.x = fields["x"]
    ann.y = fields["y"]
    ann.ax = fields["ax"]
    ann.visible = True
    if set_title:
        fig.update_layout(title=dict(text=fields["title"]))

def write_labeled_point_patch(patched, fields, set_title=True) -> None:
    """Patch the labeled-point highlight slot on an existing figure."""
    if fields is None:
        patched['data'][-1]['x'] = []
        patched['data'][-1]['y'] = []
        patched['data'][-1]['visible'] = False
        patched['layout']['annotations'][-1]['visible'] = False
        if set_title:
            patched['layout']['title']['text'] = ""
        return
    if "label" not in fields:
        patched['data'][-1]['visible'] = False
        patched['layout']['annotations'][-1]['visible'] = False
        if set_title:
            patched['layout']['title']['text'] = fields["title"]
        return
    patched['data'][-1]['x'] = [fields["x"]]
    patched['data'][-1]['y'] = [fields["y"]]
    patched['data'][-1]['marker']['color'] = fields["color"]
    patched['data'][-1]['visible'] = True
    patched['layout']['annotations'][-1]['text'] = fields["label"]
    patched['layout']['annotations'][-1]['x'] = fields["x"]
    patched['layout']['annotations'][-1]['y'] = fields["y"]
    patched['layout']['annotations'][-1]['ax'] = fields["ax"]
    patched['layout']['annotations'][-1]['visible'] = True
    if set_title:
        patched['layout']['title']['text'] = fields["title"]

def detect_gene_annotation_type(genes: pl.Series) -> str:
    """Classify gene ids as 'ensembl', 'entrez', or 'symbol' by majority vote."""
    genes = genes.drop_nulls().cast(pl.String)
    if genes.str.contains(r"^ENS[A-Z]*\d+(\.\d+)?$").mean() > 0.5:
        return "ensembl"
    if genes.str.contains(r"^\d+$").mean() > 0.5:
        return "entrez"
    return "symbol"
