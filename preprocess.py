import argparse
import json
from importlib.metadata import version

# This delimiter differentiates between covariates via double pipes
GLOBAL_DELIMITER = "||"


def load_config(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert differential results from labeled CSVs to Parquet files for visualization using ADEX. Generated output paths are written to the configuration file."
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {version('ADEX')}")
    parser.add_argument(
        "-c",
        "--config",
        metavar="CONFIG",
        default="template.json",
        help=(
            "Path to an ADEX-compatible configuration file. Defaults to "
            "template.json in the current directory. Run adex-init to create it."
        ),
    )

    parser.add_argument(
        "--outdir",
        metavar="DIRECTORY",
        help="Output parent folder. Overrides adex.preprocess.outdir (default: .adex).",
    )

    args = parser.parse_args()
    config_path = args.config

    # load processors
    from src.preprocessors import deseq2, enrichment, pseudobulk

    # load configuration json file
    config = load_config(config_path)

    preprocess_config = config["adex"]["preprocess"]
    output_dir = args.outdir if args.outdir is not None else preprocess_config.get("outdir", ".adex")
    if not isinstance(output_dir, str) or not output_dir.strip():
        parser.error("The output directory must be a nonempty path.")
    preprocess_config["outdir"] = output_dir

    # run deseq2 module
    deseq2.run(config, output_dir=output_dir, delimiter=GLOBAL_DELIMITER)

    # run enrichment module (optional)
    if "enrichment" in preprocess_config:
        enrichment.run(config, output_dir=output_dir, delimiter=GLOBAL_DELIMITER)

    # run pseudobulk module (optional)
    if "pseudobulk" in preprocess_config:
        pseudobulk.run(config, output_dir=output_dir, delimiter=GLOBAL_DELIMITER)

    with open(config_path, "w") as handle:
        json.dump(config, handle, indent=4)


if __name__ == "__main__":
    main()
