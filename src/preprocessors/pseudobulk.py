import os

import polars as pl


def run(config: dict, output_dir: str | None = None, delimiter: str = "_") -> None:
    """
    Process pseudobulk data and write output parquet files.

    Expected outputs:
        {output_dir}/pseudobulk/genes.parquet
        {output_dir}/pseudobulk/meta.parquet
        {output_dir}/pseudobulk/norm.parquet

    Args:
        config:     Parsed project config dict (the "pseudobulk" key is used).
        output_dir: Override adex.preprocess.outdir (default: ".adex").
    """
    if output_dir is None:
        output_dir = config["adex"]["preprocess"].get("outdir", ".adex")
    covariates = config["adex"]["experiment"]["covariates"]
    pb_config = config["adex"]["preprocess"]["pseudobulk"]
    input_file = pb_config["file"]
    depends_on_covariates = pb_config["depends_on_covariates"]
    bulk_label = pb_config["bulk_label"]

    # define output folder and files
    pseudobulk_output_directory = os.path.join(output_dir, "pseudobulk")
    pseudobulk_meta = os.path.join(pseudobulk_output_directory, "pseudobulk_meta.parquet")
    pseudobulk_file = os.path.join(pseudobulk_output_directory, "pseudobulk.parquet")
    os.makedirs(pseudobulk_output_directory, exist_ok=True)

    # assert if depends_on_covariates in list of covariates.
    if set(depends_on_covariates).issubset(set(covariates)) == False:
        os.error(f'ERROR: {depends_on_covariates} is not a subset of provided covariates: {covariates}')
        exit()

    # import data
    df = pl.scan_csv(input_file)

    # assert if bulk label is not found in the input file columns
    if bulk_label in df.collect_schema().keys() == False:
        os.error(f'ERROR: {bulk_label} is not a column in the input file {input_file}')
        exit()

    # define modified barcode, which is the str concatenation between the bulk label and a subset OR all covariates.
    # this is because pseudobulk data does not have to change with respect to all covariates.
    df = df.with_columns(
        pl.concat_str(
            exprs=[pl.col(i) for i in (bulk_label, depends_on_covariates)],
            separator=delimiter).alias("barcode")
    )

    # export table of depends_on_covariates, bulk_label, and modified barcode,
    # of which the barcode will be used to query the accompanying wide parquet table.
    print(f"Writing to {pseudobulk_meta}")
    df.drop(
        ["Gene", "Expression"]
    ).unique().sink_parquet(
        pseudobulk_meta
    )

    # convert from long to wide format with barcode as columns.
    # lf = df.select(["Gene", "barcode", "Expression"])
    # lf = lf.head(100_000_000)
    # barcodes = lf.select("barcode").unique().collect()["barcode"].to_list()

    # print(lf.collect().shape)

    # print(f"Writing to {pseudobulk_file}")
    # lf.pivot(
    #     on="barcode",
    #     on_columns=barcodes,
    #     index="Gene",
    #     values="Expression",
    # ).sink_parquet(pseudobulk_file)

    # this can take 10+ minutes for 140M rows!
    lf = df.select(["Gene", "barcode", "Expression"]).collect()

    print(f"Writing to {pseudobulk_file}")
    lf.pivot(
        on="barcode",
        index="Gene",
        values="Expression",
    ).write_parquet(pseudobulk_file)
