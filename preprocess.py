import argparse
import json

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
    parser.add_argument(
        "--config",
        metavar="CONFIG",
        default="config/template.json",
        help="Path an ADEX-compatible configuration file for your project",
    )

    args = parser.parse_args()

    # load processors
    from preprocessors import deseq2, gsea, pseudobulk

    # load configuration json file
    config = load_config(args.config)

    preprocess_config = config["sc-deg-explorer"]["preprocess"]

    # run deseq2 module
    deseq2.run(config, delimiter=GLOBAL_DELIMITER)

    # run gsea module (optional)
    if "gsea" in preprocess_config:
        gsea.run(config, args.config, delimiter=GLOBAL_DELIMITER)

    # run pseudobulk module (optional)
    if "pseudobulk" in preprocess_config:
        pseudobulk.run(config, delimiter=GLOBAL_DELIMITER)


if __name__ == "__main__":
    main()
