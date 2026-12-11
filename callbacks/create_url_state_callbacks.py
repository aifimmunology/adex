"""
Serialize shareable app state into the URL query string (https://dash.plotly.com/urls).

Only user inputs are serialized (covariates, gene, cutoffs, pathway, colors,
and theme); all derived state (dcc.Store dataframes, figures, grids)
is recomputed by the existing callback chain when a shared link is opened.

Flow:
    1. URL -> state: on page load, a callback reads the query string from
       dcc.Location ("url") and applies it to the sidebar controls.
    2. State -> URL: whenever a serialized control changes, a clientside
       callback rewrites the query string via history.replaceState, which
       updates the shareable URL without reloading the page, re-triggering
       the restore callback, or polluting browser history.

The pathway selection is restored separately: its dropdown options are only
populated after the covariate chain resolves (and are reset by the
PathwaySelectionMediator on covariate changes), so the requested pathway is
parked in "url-pathway-store" and applied once the options arrive.
"""

import re
from json import dumps
from urllib.parse import parse_qs, urlsplit

from dash import Input, Output, State, callback, clientside_callback, no_update


def _match_option(raw: str, options) -> object:
    """Return the typed dropdown option whose string form equals the raw URL value."""
    for option in options or []:
        if str(option) == raw:
            return option
    return no_update


def create_url_state_callbacks(components: dict) -> None:

    covariate_dds = components["dropdown_covariates"]
    slider_pval, slider_es = components["cutoff_sliders"]

    has_pathways = "dropdown_pathway" in components

    # URL parameter -> adm.DropDown; values are validated against each
    # dropdown's options so malformed/stale links fall back to defaults.
    url_dropdowns = {dd.id: dd for dd in covariate_dds}
    url_dropdowns["gene"] = components["dropdown_gene"]
    if has_pathways:
        url_dropdowns["pathway_src"] = components["dropdown_pathway_source"]

    # URL parameter -> adm.CutoffSlider; values are validated against each slider's range.
    url_sliders = {"nlp": slider_pval, "es": slider_es}

    # 1. URL -> state, applied once per page load --------------------------------

    restore_outputs = [
        Output(dd.id, "value", allow_duplicate=True) for dd in url_dropdowns.values()
    ] + [
        Output(slider.id, "value", allow_duplicate=True) for slider in url_sliders.values()
    ] + [
        Output("backgroundColor", "data", allow_duplicate=True),
        Output("foregroundColor", "data", allow_duplicate=True),
        Output("background-color-input", "value"),
        Output("foreground-color-input", "value"),
        Output("toggle-dark-mode", "value"),
    ]
    if has_pathways:
        restore_outputs.append(Output("url-pathway-store", "data"))

    @callback(
        restore_outputs,
        Input("url", "href"),
        prevent_initial_call="initial_duplicate",
    )
    def restore_state_from_url(href):
        params = {key: value[0] for key, value in parse_qs(urlsplit(href or "").query).items()}

        results = [
            _match_option(params[name], getattr(dd.dropdown, "options", None))
            if name in params else no_update
            for name, dd in url_dropdowns.items()
        ] + [
            slider.parse(params[name]) if name in params else no_update
            for name, slider in url_sliders.items()
        ]

        colors = [
            value.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else no_update
            for value in (params.get("background_color", ""), params.get("foreground_color", ""))
        ]
        theme = {"light": True, "dark": False}.get(params.get("theme"), no_update)
        results.extend([*colors, *colors, theme])

        if has_pathways:
            results.append(params.get("pathway", None))

        return results

    if has_pathways:

        @callback(
            Output("dropdown_pathway", "value", allow_duplicate=True),
            Output("url-pathway-store", "data", allow_duplicate=True),
            Input("dropdown_pathway", "options"),
            State("url-pathway-store", "data"),
            prevent_initial_call=True,
        )
        def apply_url_pathway(options, pending_label):
            """Select the URL-requested pathway once its options load, then clear the request."""
            if pending_label and options and pending_label in options:
                return pending_label, None
            return no_update, no_update

    # 2. State -> URL, rewritten on any user change -------------------------------

    writer_inputs = [Input(dd.id, "value") for dd in covariate_dds]
    writer_params = [dd.id for dd in covariate_dds]

    # gene-selection-store (not dropdown_gene) also captures plot/table clicks
    writer_inputs += [
        Input("gene-selection-store", "data"),
        Input(slider_pval.id, "value"),
        Input(slider_es.id, "value"),
    ]
    writer_params += ["gene", "nlp", "es"]

    writer_inputs += [
        Input("backgroundColor", "data"),
        Input("foregroundColor", "data"),
        Input("toggle-dark-mode", "value"),
    ]
    writer_params += ["background_color", "foreground_color", "theme"]

    if has_pathways:
        writer_inputs += [
            Input("dropdown_pathway_source", "value"),
            Input("dropdown_pathway", "value"),
        ]
        writer_params += ["pathway_src", "pathway"]

    clientside_callback(
        f"""
        function(...values) {{
            const names = {dumps(writer_params)};
            const query = new URLSearchParams();
            names.forEach((name, i) => {{
                let value = values[i];
                if (name === "theme" && typeof value === "boolean") {{
                    value = value ? "light" : "dark";
                }}
                if (value !== null && value !== undefined && value !== "") {{
                    query.set(name, value);
                }}
            }});
            const search = query.toString();
            history.replaceState(null, "", search ? "?" + search : window.location.pathname);
            return search;
        }}
        """,
        Output("url-query-store", "data"),
        writer_inputs,
        prevent_initial_call=False,
    )
