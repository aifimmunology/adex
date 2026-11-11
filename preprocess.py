import argparse
import json
from importlib.metadata import version

from src.cli import default_config_path

# This delimiter differentiates between covariates without using the regular alphabet.
# This is a mathematical Union symbol and not a U ('you').
GLOBAL_DELIMITER = "||"


def load_config(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert differential results from labeled CSVs to Parquet files, which support data visualization of differential results using ADEX. Output files should already be listed in the configuration file."
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {version('ADEX')}")
    parser.add_argument(
        "-c",
        "--config",
        metavar="CONFIG",
        help=(
            "Path to an ADEX-compatible configuration file. Defaults to "
            "config/template.json in the current directory, or the packaged "
            "template if absent."
        ),
    )

    args = parser.parse_args()
    config_path = args.config or str(default_config_path())

    # load processors
    from src.preprocessors import deseq2, gsea, pseudobulk

    # load configuration json file
    config = load_config(config_path)

    preprocess_config = config["adex"]["preprocess"]

    # run deseq2 module
    deseq2.run(config, delimiter=GLOBAL_DELIMITER)

    # run enrichment module (optional)
    if "enrichment" in preprocess_config:
        gsea.run(config, config_path, delimiter=GLOBAL_DELIMITER)

    # run pseudobulk module (optional)
    if "pseudobulk" in preprocess_config:
        pseudobulk.run(config, delimiter=GLOBAL_DELIMITER)


if __name__ == "__main__":
    main()
