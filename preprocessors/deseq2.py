import os
import polars as pl


def run(
    config: dict,
    output_dir: str = ".adex",
    write_means: bool = True,
    delimiter: str = "_",
) -> None:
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
        output_dir: Root output directory (default: ".adex").
    """

    # import important config details
    sde_config = config["sc-deg-explorer"]
    deseq2_config = sde_config["preprocess"]["deseq2"]
    covariates = sde_config["experiment"]["covariates"]

    input_file = deseq2_config["file"]
    adjp_cutoff = deseq2_config["adjp_cutoff"]
    cell_type_annotation = deseq2_config["cell_type_annotation"]["file"]
    columns_config = deseq2_config["columns"]
    summaries_plot_vary_covariates = sde_config["data"]["deseq2"]["specifications"]["summaries_plot"]["vary_covariate"][0]

    gene_col = columns_config["gene_col"]
    padj_col = columns_config["padj_col"]
    lfc_col = columns_config["lfc_col"]
    mean_col = columns_config["mean_col"]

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

    # import DEG (CSV) results; force means column to float to avoid integer inference errors
    df = pl.scan_csv(input_file, null_values=["NA"], schema_overrides={mean_col: pl.Float64})

    # Validate configured source columns exist in the input file before processing.
    source_columns = {
        "gene_col": gene_col,
        "padj_col": padj_col,
        "lfc_col": lfc_col,
        "mean_col": mean_col,
    }
    input_columns = set(df.collect_schema().names())
    missing_columns = [(key, col) for key, col in source_columns.items() if col not in input_columns]
    if missing_columns:
        for key, col in missing_columns:
            print(
                f"Error: configured DESeq2 column '{key}' -> '{col}' was not found in input file '{input_file}'."
            )
        print("DESeq2 preprocessing aborted due to missing required input columns.")
        return

    # define barcode column from covariates
    df = df.with_columns(
        pl.concat_str([pl.col(c) for c in covariates], separator=delimiter).alias("barcodes")
    )

    # calculate DEG summaries per covariate group
    summaries = (
        df.group_by(covariates)
        .agg(
            pl.len().alias("N Tested"),
            (
                (pl.col(padj_col) < pl.lit(adjp_cutoff)) & (pl.col(lfc_col) > 0)
            ).sum().alias("N Up"),
            (
                (pl.col(padj_col) < pl.lit(adjp_cutoff)) & (pl.col(lfc_col) < 0)
            ).sum().alias("N Down"),
        )
    )

    # add a color to a cell type for summaries df
    # scenario 1: annotation (CSV) exists + celltype column in DEG (CSV) --> add custom color to cell type
    if cell_type_annotation is not None or cell_type_annotation != "":
        if os.path.exists(cell_type_annotation):
            celltype_colors = pl.scan_csv(cell_type_annotation)
            summaries = summaries.join(
                celltype_colors,
                on=summaries_plot_vary_covariates
            )

    # write monolithic parquet file
    print(f"Writing to {parquet_deg}")
    df.select(covariates + ["barcodes", padj_col, lfc_col, mean_col]).sink_parquet(parquet_deg)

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
    df.pivot(on="barcodes", index=gene_col, values=padj_col).write_parquet(parquet_adjp)

    print(f"Writing to {parquet_tadjp}")
    df.pivot(on="barcodes", index=gene_col, values=padj_col).transpose(
        include_header=True, column_names=gene_col, header_name="Barcode"
    ).write_parquet(parquet_tadjp)

    # log2FC matrix (genes x barcodes) and its transpose
    print(f"Writing to {parquet_log2fc}")
    df.pivot(on="barcodes", index=gene_col, values=lfc_col).write_parquet(parquet_log2fc)

    print(f"Writing to {parquet_tlog2fc}")
    df.pivot(on="barcodes", index=gene_col, values=lfc_col).transpose(
        include_header=True, column_names=gene_col, header_name="Barcode"
    ).write_parquet(parquet_tlog2fc)

    # mean expression matrix (genes x barcodes)
    print(f"Writing to {parquet_means}")
    if write_means:
        df.with_columns(
            pl.col(mean_col).log(base=2)
        ).pivot(on="barcodes", index=gene_col, values=mean_col).write_parquet(parquet_means)
