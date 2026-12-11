import polars as pl
from plotly.express import scatter
from plotly.graph_objects import Figure
from dash_bootstrap_components import Card, CardHeader, CardBody
from dash.dcc import Graph, Loading
from .colors import DEFAULT_BACKGROUND_COLOR, DEFAULT_FOREGROUND_COLOR, point_colors

class VolcanoPlot:
    def __init__(
        self,
        id:             str,
        section_title:  str,
        p_col:          str,
        lfc_col:        str,
        gene_col:       str = "Gene"
    ):
        self.id = id
        self.section_title = section_title
        self.p_col = p_col
        self.lfc_col = lfc_col
        self.gene_col = gene_col
        self.nlp_col = f"-log10({self.p_col})"

        self.fig = {}

        self.point_colors = point_colors(DEFAULT_BACKGROUND_COLOR, DEFAULT_FOREGROUND_COLOR)

        self.build_ui()

    def plot(
        self,
        data_frame:     pl.DataFrame,
        template:       str,
        custom_data:    list,
        color_map:      dict[str, str] | None = None,
        es_cutoff:      float | None = None,
        p_cutoff:       float | None = None,
        **kwargs
    ) -> Figure:

        # Generate plot
        fig = scatter(
            data_frame = data_frame,
            x = self.lfc_col,
            y = self.nlp_col,
            color = 'Category',
            color_discrete_map = self.point_colors if color_map is None else color_map,
            render_mode = 'webgl',
            custom_data=custom_data
        )

        # add vertical and horizontal lines along axes for styling
        fig.add_vline(x=0, line_width=1, opacity=0.50)
        fig.add_hline(y=0, line_width=1, opacity=0.50)

        # dashed effect size (x) and -log10(p) (y) cutoff lines
        cutoff_line = dict(line_dash="dash", line_color='rgba(148, 148, 148, 0.58)')
        if es_cutoff is not None:
            fig.add_vline(x=es_cutoff, **cutoff_line)
            fig.add_vline(x=-1*es_cutoff, **cutoff_line)
        if p_cutoff is not None:
            fig.add_hline(y=p_cutoff, **cutoff_line)

        # set x and y axes ranges
        fig.update_xaxes(
            range=self.determine_axis_range(data_frame, self.lfc_col, type='xaxis'),
            automargin=True
        )
        fig.update_yaxes(
            range=self.determine_axis_range(data_frame, self.nlp_col, type='yaxis'),
            automargin=True
        )

        # add hover template and labels if provided
        try:
            if kwargs["hovertemplate"]:
                fig.update_traces(
                    hovertemplate=kwargs["hovertemplate"]
                )
        except KeyError:
            pass

        fig.update_traces(
            hoverlabel = {
                'align': 'left',
                'bordercolor': 'rgb(0,0,0,0)',
                'font': {
                    'color': 'white',
                    'size': 14,
                    'weight': 600,
                    'family': 'Roboto Condensed'
                }
            }
        )

        # additional styling
        fig.update_layout(
            clickmode = 'event',
            font_family='Roboto Condensed',
            font_size=14,

            autosize = True,

            xaxis=dict(title_standoff=10),
            yaxis=dict(title_standoff=25),

            template = template
        )
        
        # no legends
        fig.update_layout(showlegend=False)

        return fig

    def determine_axis_range(self, data: pl.DataFrame, column: str, type="xaxis"):

        max_value = data.select(pl.col(column).abs().max())[0, 0]

        if max_value is not None:
            max_value = max_value * 1.10
        else:
            max_value = 2

        if type == 'xaxis':
            return [-max_value, max_value]
        else:
            return [0, max_value]

    def build_ui(self):
        ui = Card([
            CardHeader(self.section_title),
            CardBody([
                Loading(
                    Graph(
                        id = self.id,
                        figure = self.fig,
                        style = {
                            'height': "100%",
                            'width': "100%"
                        },
                        config={
                            'displaylogo': False
                        }
                    ),
                overlay_style={
                    "visibility":"visible",
                    "filter": "blur(2px)"
                },
                type='circle',
                delay_show=1500
                ) # end Loading
            ]) # end CardBody
        ],
        style={
            'height': '100%',
            'width': '100%'
        } # end Card children
    ) # end Card

        self.ui = ui
