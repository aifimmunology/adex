import os
import polars as pl


def run(config: dict, output_dir: str = "results") -> None:
    """
    Process combined GSEA results and write per-source parquet files.

    The input TSV must contain a "Source" column whose values match the
    sources listed in config["gsea"]["sources"]. All sources are expected
    in a single file; this function partitions and writes them separately.

    Expected outputs per source (e.g. "Hallmark", "Reactome"):
        {output_dir}/gsea/{source}.parquet
        {output_dir}/gsea/{source}_meta.parquet
        {output_dir}/gsea/{source}_summaries.parquet

    Args:
        config:     Parsed project config dict.
        output_dir: Root output directory (default: "results").
    """
    gsea_config = config["sc-deg-explorer"]["preprocess"]["gsea"]
    input_file = gsea_config["file"]
    adjp_col = gsea_config["adjp_col"]
    nes_col = gsea_config["nes_col"]
    adjp_cutoff = gsea_config["adjp_cutoff"]
    nes_cutoff = gsea_config["nes_cutoff"]
    covariates = config["sc-deg-explorer"]["experiment"]["covariates"]
    sources = gsea_config["sources"]
    rename_columns = gsea_config.get("rename_columns", {})

    out = os.path.join(output_dir, "gsea")
    os.makedirs(out, exist_ok=True)

    df = pl.scan_csv(input_file, null_values="NA", separator="\t")

    if rename_columns:
        df = df.rename(rename_columns, strict=False)

    # add barcode column and drop rows without a pathway name
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator="_").alias("barcodes")
    ).drop_nulls("Pathway Label")

    for source in sources:
        source_lower = source.lower()
        parquet_results = os.path.join(out, f"{source_lower}.parquet")
        parquet_meta = os.path.join(out, f"{source_lower}_meta.parquet")
        parquet_summaries = os.path.join(out, f"{source_lower}_summaries.parquet")

        source_df = df.filter(pl.col("Source") == source)

        # pathway-to-gene-members mapping
        pathway_gene_df = source_df.select(["Pathway", "Pathway Label", "Pathway Genes"]).unique()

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
