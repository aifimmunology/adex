"""
This mediator is important to coordinate user click selection within the GSEA volcano plot
along with the value of a dropdown. These two visual components can overwrite the value of
the dcc.Store "pathway-selection-store", which further changes the highlighted points in the
DEG volcano plot.
"""

from dash import callback, Input, Output, State, ctx, no_update

class PathwaySelectionMediator:
    def __init__(self):
        pass

    def mediate(self,
        gsea_plot,              # Pltoly Figure
        dropdown_covariates,    # a list of adm.Dropdown objects
        dropdown_pathway,       # a single adm.Dropdown object
        pathway_col: str,       # enrichment results column holding the pathway string
    ):
        dropdown_pathway_id = dropdown_pathway.id

        @callback(
            Output("pathway-selection-store", 'data'),
            Output(dropdown_pathway.id, 'value'),

            Input(gsea_plot.id, 'clickData'),
            Input(dropdown_pathway.id, 'value'),
            State("sticky-pathway-checkbox", "value"),
            Input("gsea_df_grid", "cellClicked"),

            [Input(dd.id, 'value') for dd in dropdown_covariates],
            prevent_initial_call=True
        )
        def pathway_selection_mediator(
            click_data,
            dropdown_pathway,
            sticky_pathway_checkbox,
            click_table,
            *args
        ):

            # the pathway string is both the stored selection and the dropdown value
            covariate_dd_ids = tuple(dd.id for dd in dropdown_covariates)

            # if change in covariate dd, reset pathway selection
            # optionally, make the pathway sticky across selections with a switch.
            if ctx.triggered_id in covariate_dd_ids:
                if sticky_pathway_checkbox and dropdown_pathway is not None:
                    return dropdown_pathway, dropdown_pathway
                return None, None

            if 'grid' in ctx.triggered_id:
                if click_table is not None and click_table['colId'] == pathway_col:
                    return click_table['value'], click_table['value']
                return no_update, no_update

            # reset pathway selection store if pathway dd is cleared
            # otherwise if user makes a selection in pathway dd, set state
            if ctx.triggered_id == dropdown_pathway_id:
                return dropdown_pathway, dropdown_pathway

            # if user clicks a point, then change state and update pathway dropdown dd
            if click_data is not None:
                pathway = click_data["points"][0]["customdata"][0]
                return pathway, pathway

            return no_update, no_update

