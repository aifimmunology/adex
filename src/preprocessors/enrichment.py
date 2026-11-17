import os
import json
import polars as pl
import gseapy as gp

from src.preprocessors.build_gene_aliases import build_gene_aliases

def download_gene_sets(
    species: str = "human", source: list[str] | None = None, output_dir: str = ".adex"
) -> dict[str, list[str]]:
    """
    Download available Enrichr libraries and save a combined pathway-gene dict.

    Args:
        species: Human or mouse, also accepting Hs, Ms, and Mm codes.
        source: Library names, e.g. MSigDB_Hallmark_2020. Defaults to no libraries.
        output_dir: Parent output directory (default: ".adex").

    Returns:
        A dictionary mapping pathway names to lists of gene members.

    Unknown sources are warned about and skipped without modifying the input list.
    The output is written to {output_dir}/databases/gene-sets.json. If libraries share
    a pathway name, the last library's gene list takes precedence.
    """
    organisms = {
        "human": "Human", "hs": "Human",
        "mouse": "Mouse", "ms": "Mouse", "mm": "Mouse",
    }
    organism = organisms.get(species.lower())
    if organism is None:
        raise ValueError(f"Unsupported species: {species!r}. Expected human or mouse.")

    all_external_pathway_sources = set(gp.get_library_name(organism=organism))
    valid_sources = []
    for name in dict.fromkeys(source or []):
        if name in all_external_pathway_sources:
            valid_sources.append(name)
        else:
            print(f"WARNING: Gene-set source {name!r} is unavailable for {organism}; skipping.")

    gene_sets = {}
    for name in valid_sources:
        gene_sets.update(gp.get_library(name=name, organism=organism))

    database_dir = os.path.join(output_dir, "databases")
    outfile = os.path.join(database_dir, "gene-sets.json")
    os.makedirs(database_dir, exist_ok=True)
    print(f"Writing to {outfile}")

    with open(outfile, "w", encoding="utf-8") as handle:
        json.dump(gene_sets, handle, indent=4)
    return gene_sets

def run(
    config: dict,
    output_dir: str | None = None,
    delimiter: str = "_",
) -> None:
    """
    Process combined enrichment results into Parquet files.

    All sources (Hallmark, Reactome, ...) stay in one results file, identified
    by the column named by adex.preprocess.enrichment.columns.source_col.

    Outputs:
        {output_dir}/enrichment/results.parquet
        {output_dir}/enrichment/meta.parquet
        {output_dir}/enrichment/summaries.parquet
        {output_dir}/databases/{species}-gene-aliases.parquet (built only if missing)

    Args:
        config:     Parsed project config dict.
        output_dir: Override adex.preprocess.outdir (default: ".adex").
    """
    if output_dir is None:
        output_dir = config["adex"]["preprocess"].get("outdir", ".adex")
    species = config["adex"]["experiment"]["species"]
    species_code = "Hs" if species == "human" else "Ms"

    build_gene_aliases(output_dir=output_dir, species=species)

    enrichment_config = config["adex"]["preprocess"]["enrichment"]
    input_file = enrichment_config["file"]

    adjp_col = enrichment_config["columns"]["padj_col"]
    nes_col = enrichment_config["columns"]["es_col"]
    pathway_col = enrichment_config["columns"]["pathway_col"]
    source_col = enrichment_config["columns"]["source_col"]
    leading_edge_col = enrichment_config["columns"]["leading_edge_col"]

    adjp_cutoff = enrichment_config["adjp_cutoff"]
    nes_cutoff = enrichment_config["nes_cutoff"]

    covariates = config["adex"]["experiment"]["covariates"]

    out = os.path.join(output_dir, "enrichment")
    os.makedirs(out, exist_ok=True)

    # list of output files
    results_parquet = f"{output_dir}/enrichment/results.parquet"
    meta_parquet = f"{output_dir}/enrichment/meta.parquet"
    summaries_parquet = f"{output_dir}/enrichment/summaries.parquet"

    # scan enrichment df
    df = pl.scan_csv(input_file, null_values="NA", separator="\t").select(
        adjp_col,
        nes_col,
        pathway_col,
        source_col,
        leading_edge_col,
        *covariates
    )

    # download gene sets present in the data, not the whole database.
    pathway_gene_lookup = download_gene_sets(
        species_code, df.select(source_col).collect().to_series().to_list(),
        output_dir=output_dir,
    )

    df = df.with_columns(
        pl.col(pathway_col).replace_strict(
            {pathway: ";".join(genes) for pathway, genes in pathway_gene_lookup.items()},
            default="",
            return_dtype=pl.String,
        ).alias("Pathway Genes")
    )

    # # identify all sources of enrichment (KEGG, Hallmark, Reactome, ...)
    # sources = df.select(source_col).unique().collect().to_series().to_list()

    # add barcode column and drop rows without a pathway name
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator=delimiter).alias("barcode")
    ).drop_nulls()

    # write pathway results. Contains pval, enrichment score, pathway, covariates, barcode
    print(f"Writing to {results_parquet}")
    df.sink_parquet(results_parquet) # slightly redundant with repeating pathway genes

    # write pathway-gene member relation. contains pathway, and pathway members
    pathway_gene_df = df.select([pathway_col, "Pathway Genes", source_col]).unique()
    print(f"Writing to {meta_parquet}")
    pathway_gene_df.sink_parquet(meta_parquet)

    # write pathway summary results. contains number of significan up and down regulated pathways by covariates.
    summary = df.group_by(covariates).agg(
            pl.len().alias("N Tested"),
            (
                (pl.col(adjp_col) < pl.lit(adjp_cutoff))
                & (pl.col(nes_col) > nes_cutoff)
            ).sum().alias("N Up"),
            (
                (pl.col(adjp_col) < pl.lit(adjp_cutoff))
                & (pl.col(nes_col) < -nes_cutoff)
            ).sum().alias("N Down"),
        )
    print(f"Writing to {summaries_parquet}")
    summary.sink_parquet(summaries_parquet)
    
    """
    Example outputs
    
        df:
        ┌───────────┬──────────┬─────────────────────────────┬──────────────────────┬────────────────────────────┬──────────────────┬──────────────────┬──────────────────┬────────────────────────────┬────────────────────────────┐
        │ FDR q-val ┆ NES      ┆ Term                        ┆ Source               ┆ Lead_genes                 ┆ group1           ┆ group2           ┆ contrast         ┆ Pathway Genes              ┆ barcode                    │
        │ ---       ┆ ---      ┆ ---                         ┆ ---                  ┆ ---                        ┆ ---              ┆ ---              ┆ ---              ┆ ---                        ┆ ---                        │
        │ f64       ┆ f64      ┆ str                         ┆ str                  ┆ str                        ┆ str              ┆ str              ┆ str              ┆ str                        ┆ str                        │
        ╞═══════════╪══════════╪═════════════════════════════╪══════════════════════╪════════════════════════════╪══════════════════╪══════════════════╪══════════════════╪════════════════════════════╪════════════════════════════╡
        │ 0.0       ┆ 1.765769 ┆ Interferon Gamma Response   ┆ MSigDB_Hallmark_2020 ┆ EPSTI1;SPPL2A;PIM1;PTGS2;I ┆ LPS              ┆ Null             ┆ geo.stimulation  ┆ STAT1;ISG15;IFIT1;MX1;IFIT ┆ LPS||Null||geo.stimulation │
        │           ┆          ┆                             ┆                      ┆ FI44…                      ┆                  ┆                  ┆                  ┆ 3;IF…                      ┆                            │
        │ 0.0       ┆ 1.743222 ┆ TNF-alpha Signaling via     ┆ MSigDB_Hallmark_2020 ┆ CCL4;GADD45B;PLEK;PTGS2;TA ┆ LPS              ┆ Null             ┆ geo.stimulation  ┆ JUNB;CXCL2;ATF3;NFKBIA;TNF ┆ LPS||Null||geo.stimulation │
        │           ┆          ┆ NF-kB                       ┆                      ┆ NK;C…                      ┆                  ┆                  ┆                  ┆ AIP3…                      ┆                            │
        │ 0.0       ┆ 1.691963 ┆ Interferon Alpha Response   ┆ MSigDB_Hallmark_2020 ┆ EPSTI1;IFITM1;OAS1;IFI44;I ┆ LPS              ┆ Null             ┆ geo.stimulation  ┆ MX1;ISG15;OAS1;IFIT3;IFI44 ┆ LPS||Null||geo.stimulation │
        │           ┆          ┆                             ┆                      ┆ FI44…                      ┆                  ┆                  ┆                  ┆ ;IFI…                      ┆                            │
        │ 0.0       ┆ 1.674508 ┆ Inflammatory Response       ┆ MSigDB_Hallmark_2020 ┆ IFITM1;GPR132;IL12B;CD48;C ┆ LPS              ┆ Null             ┆ geo.stimulation  ┆ CXCL10;CCL2;CCL5;FPR1;CCL2 ┆ LPS||Null||geo.stimulation │
        │           ┆          ┆                             ┆                      ┆ CRL2…                      ┆                  ┆                  ┆                  ┆ 0;IL…                      ┆                            │
        │ 0.00021   ┆ 1.530915 ┆ IL-6/JAK/STAT3 Signaling    ┆ MSigDB_Hallmark_2020 ┆ PIM1;SOCS3;CXCL1;IL6;PTPN1 ┆ LPS              ┆ Null             ┆ geo.stimulation  ┆ IL4R;IL6ST;STAT1;IL1R1;CSF ┆ LPS||Null||geo.stimulation │
        │           ┆          ┆                             ┆                      ┆ ;MAP…                      ┆                  ┆                  ┆                  ┆ 2RB;…                      ┆                            │
        │ …         ┆ …        ┆ …                           ┆ …                    ┆ …                          ┆ …                ┆ …                ┆ …                ┆ …                          ┆ …                          │
        │ 1.0       ┆ 0.735644 ┆ Angiogenesis                ┆ MSigDB_Hallmark_2020 ┆ PF4;FGFR1                  ┆ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ VCAN;POSTN;FSTL1;LRPAP1;ST ┆ Flu.Year.1.Day.7||Flu.Year │
        │           ┆          ┆                             ┆                      ┆                            ┆                  ┆                  ┆                  ┆ C1;L…                      ┆ .1.D…                      │
        │ 1.0       ┆ 0.735263 ┆ KRAS Signaling Dn           ┆ MSigDB_Hallmark_2020 ┆ GTF3C5;KRT1;CAMK1D;NRIP2;S ┆ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ CDH16;SPTBN2;FGFR3;NOS1;PD ┆ Flu.Year.1.Day.7||Flu.Year │
        │           ┆          ┆                             ┆                      ┆ IDT1…                      ┆                  ┆                  ┆                  ┆ E6B;…                      ┆ .1.D…                      │
        │ 0.993004  ┆ 0.725408 ┆ Oxidative Phosphorylation   ┆ MSigDB_Hallmark_2020 ┆ NDUFB8;FXN;NDUFV1;MRPS11;I ┆ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ NDUFS3;UQCRB;NDUFS2;SDHA;U ┆ Flu.Year.1.Day.7||Flu.Year │
        │           ┆          ┆                             ┆                      ┆ DH3G…                      ┆                  ┆                  ┆                  ┆ QCRC…                      ┆ .1.D…                      │
        │ 0.929703  ┆ 0.70976  ┆ Myogenesis                  ┆ MSigDB_Hallmark_2020 ┆ LPIN1;SH2B1;AK1;MYL4;MYLK; ┆ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ ACTA1;TNNI2;MYL1;TNNC1;TNN ┆ Flu.Year.1.Day.7||Flu.Year │
        │           ┆          ┆                             ┆                      ┆ SSPN…                      ┆                  ┆                  ┆                  ┆ C2;M…                      ┆ .1.D…                      │
        │ 0.880251  ┆ 0.690941 ┆ UV Response Dn              ┆ MSigDB_Hallmark_2020 ┆ PRDM2;WDR37;CAV1;LTBP1;PMP ┆ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ TJP1;NFIB;TGFBR3;TFPI;MMP1 ┆ Flu.Year.1.Day.7||Flu.Year │
        │           ┆          ┆                             ┆                      ┆ 22;S…                      ┆                  ┆                  ┆                  ┆ 6;AB…                      ┆ .1.D…                      │
        └───────────┴──────────┴─────────────────────────────┴──────────────────────┴────────────────────────────┴──────────────────┴──────────────────┴──────────────────┴────────────────────────────┴────────────────────────────┘

        pathway_gene_df:
        ┌────────────────────────────┬─────────────────────────────────┬──────────────────────┐
        │ Term                       ┆ Pathway Genes                   ┆ Source               │
        │ ---                        ┆ ---                             ┆ ---                  │
        │ str                        ┆ str                             ┆ str                  │
        ╞════════════════════════════╪═════════════════════════════════╪══════════════════════╡
        │ Notch Signaling            ┆ JAG1;NOTCH3;NOTCH2;APH1A;HES1;… ┆ MSigDB_Hallmark_2020 │
        │ IL-2/STAT5 Signaling       ┆ SOCS2;CISH;PIM1;IL2RA;TNFRSF4;… ┆ MSigDB_Hallmark_2020 │
        │ p53 Pathway                ┆ CDKN1A;BTG2;MDM2;CCNG1;FAS;TOB… ┆ MSigDB_Hallmark_2020 │
        │ Unfolded Protein Response  ┆ ATF4;HERPUD1;PARN;EXOSC4;HSP90… ┆ MSigDB_Hallmark_2020 │
        │ UV Response Up             ┆ NXF1;SLC6A8;BAK1;CDC5L;HSPA2;P… ┆ MSigDB_Hallmark_2020 │
        │ …                          ┆ …                               ┆ …                    │
        │ Adipogenesis               ┆ FABP4;ADIPOQ;PPARG;LIPE;DGAT1;… ┆ MSigDB_Hallmark_2020 │
        │ Apical Junction            ┆ ACTN1;CLDN7;ACTN3;CLDN19;DLG1;… ┆ MSigDB_Hallmark_2020 │
        │ Pancreas Beta Cells        ┆ PAX6;NEUROD1;ISL1;NKX2-2;PCSK1… ┆ MSigDB_Hallmark_2020 │
        │ heme Metabolism            ┆ ALAS2;PPOX;FECH;HMBS;GYPB;ALAD… ┆ MSigDB_Hallmark_2020 │
        │ Wnt-beta Catenin Signaling ┆ MYC;CTNNB1;JAG2;NOTCH1;DLL1;AX… ┆ MSigDB_Hallmark_2020 │
        └────────────────────────────┴─────────────────────────────────┴──────────────────────┘        

        summaries:
        ┌──────────────────┬──────────────────┬──────────────────┬──────────┬──────┬────────┐
        │ group1           ┆ group2           ┆ contrast         ┆ N Tested ┆ N Up ┆ N Down │
        │ ---              ┆ ---              ┆ ---              ┆ ---      ┆ ---  ┆ ---    │
        │ str              ┆ str              ┆ str              ┆ u32      ┆ u32  ┆ u32    │
        ╞══════════════════╪══════════════════╪══════════════════╪══════════╪══════╪════════╡
        │ Flu.Year.1.Day.7 ┆ Flu.Year.1.Day.0 ┆ sample.visitName ┆ 50       ┆ 0    ┆ 20     │
        │ LPS              ┆ Null             ┆ geo.stimulation  ┆ 50       ┆ 7    ┆ 0      │
        │ SEB              ┆ Null             ┆ geo.stimulation  ┆ 50       ┆ 15   ┆ 0      │
        │ PolyIC           ┆ Null             ┆ geo.stimulation  ┆ 50       ┆ 7    ┆ 0      │
        │ LPS              ┆ SEB              ┆ geo.stimulation  ┆ 50       ┆ 0    ┆ 8      │
        │ LPS              ┆ PolyIC           ┆ geo.stimulation  ┆ 50       ┆ 2    ┆ 0      │
        │ SEB              ┆ PolyIC           ┆ geo.stimulation  ┆ 50       ┆ 10   ┆ 1      │
        └──────────────────┴──────────────────┴──────────────────┴──────────┴──────┴────────┘
"""