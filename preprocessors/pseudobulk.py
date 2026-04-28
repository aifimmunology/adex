import polars as pl


def run(input_file: str, config: dict, output_dir: str = "results") -> None:
    """
    Process pseudobulk data and write output parquet files.

    Expected outputs:
        {output_dir}/pseudobulk/genes.parquet
        {output_dir}/pseudobulk/meta.parquet
        {output_dir}/pseudobulk/norm.parquet

    Args:
        input_file: Path to the pseudobulk input file.
        config:     Parsed project config dict (the "pseudobulk" key is used).
        output_dir: Root output directory (default: "results").
    """
    pb_config = config["pseudobulk"]
    grouping_label = pb_config["grouping_label"]

    out = f"{output_dir}/pseudobulk"

    # TODO: implement pseudobulk processing logic
    # df = pl.scan_csv(input_file)
    # ...
    # df.write_parquet(f"{out}/genes.parquet")
    # df.write_parquet(f"{out}/meta.parquet")
    # df.write_parquet(f"{out}/norm.parquet")

    raise NotImplementedError("Pseudobulk processing logic is not yet implemented.")
