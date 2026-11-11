import os
import json
import gzip
import polars as pl


def run(
    config: dict,
    config_path: str,
    output_dir: str = ".adex",
    delimiter: str = "_",
) -> None:
    """
    Process combined GSEA results and write per-source parquet files.

    The input TSV must contain the column named by config["...]["preprocess"]
    ["enrichment"]["source_col"]; its distinct values are the sources. All sources
    are expected in a single file; this function partitions them separately.

    Expected outputs per source (e.g. "Hallmark", "Reactome"):
        {output_dir}/gsea/{source}.parquet
        {output_dir}/gsea/{source}_meta.parquet
        {output_dir}/gsea/{source}_summaries.parquet

    Per-source file locations are written back to the input config under
    config["adex"]["data"]["enrichment"][source].

    Args:
        config:      Parsed project config dict.
        config_path: Path to the input config JSON, rewritten with the
                     per-source file locations.
        output_dir:  Root output directory (default: ".adex").
    """
    enrichment_config = config["adex"]["preprocess"]["enrichment"]
    input_file = enrichment_config["file"]
    gmt_file = enrichment_config["gmt"]

    adjp_col = enrichment_config["adjp_col"]
    nes_col = enrichment_config["nes_col"]
    pathway_col = enrichment_config["pathway_col"]
    source_col = enrichment_config["source_col"]
    leading_edge_col = enrichment_config["leading_edge_col"]

    adjp_cutoff = enrichment_config["adjp_cutoff"]
    nes_cutoff = enrichment_config["nes_cutoff"]

    covariates = config["adex"]["experiment"]["covariates"]

    out = os.path.join(output_dir, "gsea")
    os.makedirs(out, exist_ok=True)

    # list of output files
    results_parquet = f"{output_dir}/gsea/results.parquet"
    meta_parquet = f"{output_dir}/gsea/meta.parquet"
    summaries_parquet = f"{output_dir}/gsea/summaries.parquet"

    # scan gsea df
    df = pl.scan_csv(input_file, null_values="NA", separator="\t").select(
        adjp_col,
        nes_col,
        pathway_col,
        source_col,
        leading_edge_col,
        *covariates
    )

    # read gmt file in json format; support both .json and .json.gz
    if gmt_file.endswith('.gz'):
        with gzip.open(gmt_file, 'rt', encoding='utf-8') as f:
            gmt = json.load(f)
    else:
        with open(gmt_file, 'r', encoding='utf-8') as f:
            gmt = json.load(f)
        
    # build pathway -> ";"-delimited gene members lookup from gmt (pathway -> geneSymbols)
    gmt_genes = {
        pathway: ";".join(meta.get("geneSymbols", []))
        for pathway, meta in gmt.items()
    }
    gmt_lookup = pl.DataFrame(
        {
            pathway_col: list(gmt_genes.keys()),
            "Pathway Genes": list(gmt_genes.values()),
        }
    ).lazy()

    # warn about pathways present in results but absent from the gmt
    result_pathways = set(
        df.select(pathway_col).unique().collect().to_series().to_list()
    )
    missing = sorted(result_pathways - set(gmt_genes))
    if missing:
        print(f"WARNING: {len(missing)} pathway(s) found in analysis but not found in {gmt_file}:")
        for p in missing:
            print(f"  - {p}")

    # attach 'Pathway Genes' column; empty string when pathway missing from gmt
    df = df.join(gmt_lookup, on=pathway_col, how="left").with_columns(
        pl.col("Pathway Genes").fill_null("")
    )

    # identify all sources of enrichment (KEGG, Hallmark, Reactome, ...)
    sources = df.select(source_col).unique().collect().to_series().to_list()

    # add barcode column and drop rows without a pathway name
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator=delimiter).alias("barcode")
    ).drop_nulls()
    
    # add a Pathway Label to make name fancier to read:
    # drop the leading source token, join the rest, title-case it
    # e.g. "HALLMARK_TNFA_SIGNALING_VIA_NFKB" -> "Tnfa Signaling Via Nfkb"
    df = df.with_columns(
        pl.col(pathway_col)
        .str.split("_")
        .list.slice(1)
        .list.join(" ")
        .str.to_titlecase()
        .alias("Pathway Label")
    )

    # write pathway results. Contains pval, enrichment score, pathway, covariates, barcode
    print(f"Writing to {results_parquet}")
    # df.select(pl.exclude(["Pathway Label", "Pathway Genes"])).sink_parquet(results_parquet) # try to bundle everything into one df because don't want to introduce another join in the back-end logic.
    df.sink_parquet(results_parquet) # slightly redundant with repeating pathway genes

    # write pathway-gene member relation. contains pathway, pathway label, and pathway members
    pathway_gene_df = df.select([pathway_col, "Pathway Label", "Pathway Genes", "Source"]).unique()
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

    # write global GSEA output files into config
    config["adex"]["data"]["enrichment"] = {
        "specifications": {
            "file_type": "parquet"
        },
        "files": {
            "results": results_parquet,
            "meta": meta_parquet,
            "summaries": summaries_parquet
        }
    }
    
    with open(config_path, "w") as f:
        json.dump(config, f, indent=4)

    """
    Example outputs
    
        df:

        pathway_gene_df:
        ┌─────────────────────────────────┬─────────────────────────────────┬─────────────────────────────────┐
        │ Pathway                         ┆ Pathway Label                   ┆ Pathway Genes                   │
        │ ---                             ┆ ---                             ┆ ---                             │
        │ str                             ┆ str                             ┆ str                             │
        ╞═════════════════════════════════╪═════════════════════════════════╪═════════════════════════════════╡
        │ WP_DNA_DAMAGE_RESPONSE_ONLY_AT… ┆ Dna Damage Response Only Atm D… ┆ ABL1;AKT1;AKT2;AKT3;APC;ATM;AX… │
        │ REACTOME_INTERLEUKIN_7_SIGNALI… ┆ Interleukin 7 Signaling         ┆ BRWD1;CISH;CRLF2;H3C1;H3C10;H3… │
        │ REACTOME_FATTY_ACID_METABOLISM  ┆ Fatty Acid Metabolism           ┆ ABCC1;ABCD1;ACAA1;ACAA2;ACACA;… │
        │ WP_CORTICOTROPINRELEASING_HORM… ┆ Corticotropinreleasing Hormone… ┆                                 │
        │ REACTOME_GLUCONEOGENESIS        ┆ Gluconeogenesis                 ┆ ALDOA;ALDOB;ALDOC;ENO1;ENO2;EN… │
        │ …                               ┆ …                               ┆ …                               │
        │ REACTOME_CASPASE_ACTIVATION_VI… ┆ Caspase Activation Via Extrins… ┆ APPL1;CASP3;CASP8;CASP9;CD14;C… │
        │ REACTOME_SIGNALING_BY_FGFR2_IN… ┆ Signaling By Fgfr2 In Disease   ┆ FGF1;FGF10;FGF16;FGF17;FGF18;F… │
        │ BIOCARTA_BARRESTIN_SRC_PATHWAY  ┆ Barrestin Src Pathway           ┆ ADCY1;ARRB1;DNM1;FGR;GNAS;GRK2… │
        │ WP_DIFFERENTIATION_PATHWAY      ┆ Differentiation Pathway         ┆                                 │
        │ BIOCARTA_INFLAM_PATHWAY         ┆ Inflam Pathway                  ┆ CD4;CSF1;CSF2;CSF3;CXCL8;HLA-D… │
        └─────────────────────────────────┴─────────────────────────────────┴─────────────────────────────────┘
        
        summaries:
    """