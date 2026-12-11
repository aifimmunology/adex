from dash import Input, Output, callback, ctx, dcc, html, no_update


class CutoffSlider:
    """dcc.Slider paired with a dcc.Input(type="number"); the slider's value is the source of truth."""

    def __init__(self, id: str, label: str, min: float, max: float, step: float, value: float, marks: dict | None = None):

        self.id = id
        self.input_id = f"{id}_input"
        self.min = min
        self.max = max

        self.slider = dcc.Slider(
            id=self.id,
            min=min,
            max=max,
            step=step,
            value=value,
            marks=marks,
            tooltip={"placement": "bottom", "always_visible": False},
            className="dbc",
        )

        self.input = dcc.Input(
            id=self.input_id,
            type="number",
            min=min,
            max=max,
            step=step,
            value=value,
            debounce=True,
            style={"width": "5rem", "fontSize": "0.90rem"},
            className="form-control form-control-sm"
        )

        self.ui = html.Div([
            html.Div([
                html.B(label, style={"fontSize": "1rem"}),
                self.input,
            ], style={"display": "flex", "justifyContent": "space-between", "alignItems": "center", "marginBottom": "0.5rem"}),
            self.slider,
        ], style={"marginBottom": "0.75rem"})

        @callback(
            Output(self.id, "value"),
            Output(self.input_id, "value"),
            Input(self.id, "value"),
            Input(self.input_id, "value"),
            prevent_initial_call=True,
        )
        def sync_slider_and_input(slider_value, input_value):
            if ctx.triggered_id == self.input_id:
                # dcc.Input yields None for empty or out-of-range entries
                if input_value is None:
                    return no_update, slider_value
                return input_value, no_update
            return no_update, slider_value

    def parse(self, raw: str):
        """Return raw as a float within [min, max], or no_update if invalid."""
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return no_update
        return value if self.min <= value <= self.max else no_update
