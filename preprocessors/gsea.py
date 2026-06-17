import os
import json
import gzip
import polars as pl


def run(config: dict, config_path: str, output_dir: str = "results") -> None:
    """
    Process combined GSEA results and write per-source parquet files.

    The input TSV must contain the column named by config["...]["preprocess"]
    ["gsea"]["source_col"]; its distinct values are the sources. All sources
    are expected in a single file; this function partitions them separately.

    Expected outputs per source (e.g. "Hallmark", "Reactome"):
        {output_dir}/gsea/{source}.parquet
        {output_dir}/gsea/{source}_meta.parquet
        {output_dir}/gsea/{source}_summaries.parquet

    Per-source file locations are written back to the input config under
    config["sc-deg-explorer"]["data"]["gsea"][source].

    Args:
        config:      Parsed project config dict.
        config_path: Path to the input config JSON, rewritten with the
                     per-source file locations.
        output_dir:  Root output directory (default: "results").
    """
    gsea_config = config["sc-deg-explorer"]["preprocess"]["gsea"]
    input_file = gsea_config["file"]
    gmt_file = gsea_config["gmt"]

    adjp_col = gsea_config["adjp_col"]
    nes_col = gsea_config["nes_col"]
    pathway_col = gsea_config["pathway_col"]
    source_col = gsea_config["source_col"]
    leading_edge_col = gsea_config["leading_edge_col"]

    adjp_cutoff = gsea_config["adjp_cutoff"]
    nes_cutoff = gsea_config["nes_cutoff"]

    covariates = config["sc-deg-explorer"]["experiment"]["covariates"]

    out = os.path.join(output_dir, "gsea")
    os.makedirs(out, exist_ok=True)

    # scan gsea df
    df = pl.scan_csv(input_file, null_values="NA", separator="\t")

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
        pl.concat_str([pl.col(c) for c in covariates], separator="_").alias("barcode")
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

    # existing dict holds global "specifications"/"file"; add a sub-key per source
    data_gsea = config["sc-deg-explorer"]["data"]["gsea"]

    # write files per source
    for source in sources:
        source_lower = source.lower()
        parquet_results = os.path.join(out, f"{source_lower}.parquet")
        parquet_meta = os.path.join(out, f"{source_lower}_meta.parquet")
        parquet_summaries = os.path.join(out, f"{source_lower}_summaries.parquet")

        source_df = df.filter(pl.col(source_col) == source)

        pathway_gene_df = source_df.select([pathway_col, "Pathway Label", "Pathway Genes"]).unique()

        # summary counts per covariate group
        summary = source_df.group_by(covariates).agg(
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

        print(f"Writing to {parquet_results}")
        source_df.sink_parquet(parquet_results)

        print(f"Writing to {parquet_meta}")
        pathway_gene_df.sink_parquet(parquet_meta)

        print(f"Writing to {parquet_summaries}")
        summary.sink_parquet(parquet_summaries)

        data_gsea[source] = {
            "specifications": {
                "file_type": "parquet"
            },
            "files": {
                "results": parquet_results,
                "meta": parquet_meta,
                "summaries": parquet_summaries
            }
        }

    # write the updated config (with per-source file locations) back to disk
    with open(config_path, "w") as f:
        json.dump(config, f, indent=4)