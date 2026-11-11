"""
GenePanel class to build a Dash component for displaying gene information 
retrieved from the MyGene.info API.
Source of inspiration: https://github.com/aifimmunology/data-apps-vis/blob/development/apps/parse-10m-cyto-deg/components/gene_panel.py
"""
import re

from mygene import MyGeneInfo
from dash_bootstrap_components import Card, CardHeader, CardBody, ListGroup, ListGroupItem
from dash import Input, Output, callback, html, no_update

class GenePanel():
    """
    GenePanel is a UI component that displays Gene 
    information pulled from the MyGene.info database.

    Attributes:
        id (str): Component ID for the gene selection panel.
        gene_info_id (str): Component ID for the gene info display container.
        feature (str): Label or type of feature (default: "Gene").
        ui (Component): Cached Dash layout component representing the panel.
    """
    def __init__(
        self,
        id:             str,
        gene_info_id:   str,
        output_div:     str = "gene_info_panel",
        input_store:    str = "gene-selection-store",
        feature:        str = "Gene"
    ):
        """
        Initialize the GenePanel object with layout and identifiers.

        Args:
            id (str): Unique ID for the gene panel container.
            gene_info_id (str): ID for the dynamic gene info content.
            feature (str): Type of entity being displayed (default: "Gene").
        """
        self.id = id
        self.gene_info_id = gene_info_id
        self.output_div = output_div
        self.input_store = input_store
        self.feature = feature

        self.ui = None

        self.build_gene_panel()

        @callback(
            Output(self.output_div, "children"),
            Input(self.input_store, "data")
        )
        def gene_panel_display(gene):

            if gene is None:
                return no_update
            else:
                info_panel=self.build_info_panel(gene)
            return info_panel

    def build_gene_panel(self):
        """
        Builds the top-level layout (a Bootstrap card) for gene selection.

        This is a static wrapper UI that provides a container where gene 
        information can be dynamically rendered in `self.gene_info_id`.

        Sets:
            self.ui (Card): Dash component containing the gene info layout.
        """
        ui = Card([
            CardBody(id=self.gene_info_id)
        ], style={
            'height': '100%',
            'width': '100%'
        })

        self.ui = ui

    @staticmethod
    def prepare_query(gene: str) -> tuple[str, str]:
        """Return a trimmed gene identifier and the matching MyGene scope."""
        gene = gene.strip()
        if not gene:
            raise ValueError("Gene query cannot be empty.")

        if re.fullmatch(r"ENS[A-Z]*\d+(?:\.\d+)?", gene, flags=re.IGNORECASE):
            return gene, "ensemblgene"
        if gene.isdecimal():
            return gene, "entrezgene"
        if re.fullmatch(
            r"(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9][A-Z][A-Z0-9]{2}[0-9]|[A-NR-Z0-9]{10})(?:-\d+)?",
            gene,
            flags=re.IGNORECASE,
        ):
            return gene, "uniprot"
        return gene, "symbol"

    @staticmethod
    def select_gene_result(results: list[dict]) -> dict | None:
        """Select the best human/mouse hit, preferring human on score ties."""
        best_result = None
        best_score = float("-inf")
        for result in results:
            if result.get("notfound"):
                continue

            species_name = {9606: "human", 10090: "mouse"}.get(
                result.get("taxid")
            )
            if species_name is None:
                continue

            score = result.get("_score", 0)
            if not isinstance(score, (int, float)):
                score = 0
            if score > best_score or (
                score == best_score and species_name == "human"
                and (best_result is None or best_result.get("taxid") != 9606)
            ):
                best_result = result
                best_score = score

        return best_result

    def query_mygene(
        self,
        gene: str,
        fields: list[str] | None = None,
    ) -> dict | None:
        """Fetch metadata and taxonomy in one request for a gene identifier.

        Defaults to name, alias, and summary. Taxid is always requested so the
        best human/mouse hit can be selected without a second API request.
        """
        mg = MyGeneInfo()

        gene, scope = self.prepare_query(gene)
        query_fields = list(fields) if fields is not None else ["name", "alias", "summary"]
        if "taxid" not in query_fields:
            query_fields.append("taxid")

        results = mg.querymany(
            qterms=gene,
            scopes=scope,
            fields=query_fields,
            species="human,mouse",
            verbose=False,
        )
        mygene_results = self.select_gene_result(results)

        if mygene_results is None:
            return None

        aliases = mygene_results.get("alias")
        if isinstance(aliases, list):
            mygene_results["alias"] = (
                "; ".join(aliases)
                if aliases
                else "No gene aliases according to the MyGene database."
            )
        elif not aliases:
            mygene_results["alias"] = (
                "No gene aliases according to the MyGene database."
            )

        mygene_results.setdefault(
            "summary",
            "Summary unavailable according to the MyGene database.",
        )

        return mygene_results

    def build_info_panel(self, gene: str):
        """
        Constructs a Bootstrap-styled info panel displaying gene metadata.

        Args:
            gene (str): Gene symbol used for querying MyGene.info.

        Returns:
            ListGroup: A Dash Bootstrap list of items showing gene metadata or a warning if the gene is not found.
        """
        mygene_results = self.query_mygene(gene = gene)

        if mygene_results is None:
            ui = Card([
                    CardHeader(f"Gene Info for {gene}"),
                        ListGroup([
                            ListGroupItem(html.B(f'Gene Info for {gene}')),
                            ListGroupItem('Gene symbol not found in MyGene Database')
                        ])
                    ])
        else:
            ui = Card([
                    CardHeader(f"Gene Info for {gene}"),
                        ListGroup([
                            ListGroupItem([
                                html.B('Gene Name: '),
                                html.Span(mygene_results['name'])
                            ]),
                            ListGroupItem([
                                html.B('Gene Aliases: '),
                                html.Span(mygene_results['alias'])
                            ]),
                            ListGroupItem([
                                html.B('Gene Summary: '),
                                html.Span(mygene_results['summary'])
                            ])
                    ])
            ])

        return ui
