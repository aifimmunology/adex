import os
import polars as pl


def run(input_file: str, config: dict, output_dir: str = "results") -> None:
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
        input_file: Path to the combined GSEA results TSV (or TSV.gz).
        config:     Parsed project config dict.
        output_dir: Root output directory (default: "results").
    """
    gsea_config = config["gsea"]
    adjp_col = gsea_config["adjp_col"]
    nes_col = gsea_config["nes_col"]
    adjp_cutoff = gsea_config["adjp_cutoff"]
    nes_cutoff = gsea_config["nes_cutoff"]
    covariates = config["project"]["covariates"]
    sources = gsea_config["sources"]
    rename_columns = gsea_config.get("rename_columns", {})

    out = f"{output_dir}/gsea"
    os.makedirs(out, exist_ok=True)

    df = pl.scan_csv(input_file, null_values="NA", separator="\t")

    if rename_columns:
        df = df.rename(rename_columns, strict=False)

    # add barcode column and drop rows without a pathway name
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator="_").alias("barcodes")
    ).drop_nulls("Pathway")

    for source in sources:
        source_df = df.filter(pl.col("Source") == source)

        # pathway-to-gene-members mapping
        pathway_gene_df = source_df.select(["Pathway", "Pathway Genes"]).unique()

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

        source_df.sink_parquet(f"{out}/{source}.parquet")
        pathway_gene_df.sink_parquet(f"{out}/{source}_meta.parquet")
        summary.sink_parquet(f"{out}/{source}_summaries.parquet")
