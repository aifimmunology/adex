import os
import polars as pl


def run(config: dict, output_dir: str = "results", write_means: bool = True) -> None:
    """
    Process DESeq2 results and write output parquet files.

    Expected outputs:
        {output_dir}/deg/meta.parquet
        {output_dir}/deg/summaries.parquet
        {output_dir}/deg/adjp.parquet
        {output_dir}/deg/log2fc.parquet
        {output_dir}/deg/means.parquet
        {output_dir}/deg/t-adjp.parquet
        {output_dir}/deg/t-log2fc.parquet

    Args:
        config:     Parsed project config dict.
        output_dir: Root output directory (default: "results").
    """

    # import important config details
    sde_config = config["sc-deg-explorer"]
    deseq2_config = sde_config["preprocess"]["deseq2"]
    input_file = deseq2_config["file"]
    covariates = sde_config["experiment"]["covariates"]
    adjp_cutoff = deseq2_config["adjp_cutoff"]
    cell_type_annotation = deseq2_config["cell_type_annotation"]["file"]
    rename_columns = deseq2_config.get("rename_columns")

    # define output folder and files
    output_folder = os.path.join(output_dir, "deg")
    os.makedirs(output_folder, exist_ok=True)

    parquet_deg = os.path.join(output_dir, "deg/deg.parquet")
    parquet_meta = os.path.join(output_folder, "meta.parquet")
    parquet_summaries = os.path.join(output_folder, "summaries.parquet")
    parquet_adjp = os.path.join(output_folder, "adjp.parquet")
    parquet_tadjp = os.path.join(output_folder, "t-adjp.parquet")
    parquet_log2fc = os.path.join(output_folder, "log2fc.parquet")
    parquet_tlog2fc = os.path.join(output_folder, "t-log2fc.parquet")
    parquet_means = os.path.join(output_folder, "means.parquet")

    # import DEG (CSV) results; force baseMean to float to avoid integer inference errors
    df = pl.scan_csv(input_file, null_values=["NA"], schema_overrides={"baseMean": pl.Float64})

    if rename_columns:
        df = df.rename(rename_columns, strict=False)

    # define barcode column from covariates
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator="_").alias("barcodes")
    )

    # calculate DEG summaries per covariate group
    summaries = (
        df.group_by(covariates)
        .agg(
            pl.len().alias("N Tested"),
            (
                (pl.col("adjP") < pl.lit(adjp_cutoff)) & (pl.col("log2FC") > 0)
            ).sum().alias("N Up"),
            (
                (pl.col("adjP") < pl.lit(adjp_cutoff)) & (pl.col("log2FC") < 0)
            ).sum().alias("N Down"),
        )
    )

    # add a color to a cell type for summaries df
    # scenario 1: annotation (CSV) exists + celltype column in DEG (CSV) --> add custom color to cell type
    if os.path.exists(cell_type_annotation):
        celltype_colors = pl.scan_csv(cell_type_annotation, schema_overrides={"baseMean": pl.Float32})
        summaries = summaries.join(celltype_colors, on="Cell Type")

    # write monolithic parquet file
    print(f"Writing to {parquet_deg}")
    df.select(covariates + ["barcodes", "adjP", "log2FC", "mean"]).sink_parquet(parquet_deg)

    # write metadata (unique barcode-to-covariate mapping)
    print(f"Writing to {parquet_meta}")
    df.select(["barcodes"] + covariates).unique().sink_parquet(parquet_meta)

    # write summaries
    print(f"Writing to {parquet_summaries}")
    summaries.sink_parquet(parquet_summaries)

    # collect for pivot operations (streaming reduces peak memory usage)
    df = df.collect(engine="streaming")

    # adjP matrix (genes x barcodes) and its transpose
    print(f"Writing to {parquet_adjp}")
    df.pivot(on="barcodes", index="Gene", values="adjP").write_parquet(parquet_adjp)

    print(f"Writing to {parquet_tadjp}")
    df.pivot(on="barcodes", index="Gene", values="adjP").transpose(
        include_header=True, column_names="Gene", header_name="Barcode"
    ).write_parquet(parquet_tadjp)

    # log2FC matrix (genes x barcodes) and its transpose
    print(f"Writing to {parquet_log2fc}")
    df.pivot(on="barcodes", index="Gene", values="log2FC").write_parquet(parquet_log2fc)

    print(f"Writing to {parquet_tlog2fc}")
    df.pivot(on="barcodes", index="Gene", values="log2FC").transpose(
        include_header=True, column_names="Gene", header_name="Barcode"
    ).write_parquet(parquet_tlog2fc)

    # mean expression matrix (genes x barcodes)
    print(f"Writing to {parquet_means}")
    if write_means:
        df.with_columns(
            pl.col("mean").log(base=2)
        ).pivot(on="barcodes", index="Gene", values="mean").write_parquet(parquet_means)
