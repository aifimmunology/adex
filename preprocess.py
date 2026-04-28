import argparse
import json
import sys


def load_config(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Preprocess sc-DEG pipeline results into viewer-ready parquet files."
    )
    parser.set_defaults(func=parser.print_help)

    # --- global options -------------------------------------------------------
    global_group = parser.add_argument_group("global options")
    global_group.add_argument(
        "--config",
        required=True,
        metavar="FILE",
        help="Path to the project config JSON file.",
    )
    global_group.add_argument(
        "--output",
        default="results",
        metavar="DIR",
        help="Root output directory (default: results).",
    )

    # --- deseq2 options -------------------------------------------------------
    deseq2_group = parser.add_argument_group("deseq2 options")
    deseq2_group.add_argument(
        "--deseq2",
        required=True,
        metavar="FILE",
        help="Path to DESeq2 results CSV (required).",
    )
    deseq2_group.add_argument(
        "--no-means",
        action="store_true",
        help="Skip writing the means.parquet output.",
    )

    # --- gsea options ---------------------------------------------------------
    gsea_group = parser.add_argument_group("gsea options")
    gsea_group.add_argument(
        "--gsea",
        metavar="FILE",
        help="Path to combined GSEA results TSV (optional).",
    )

    # --- pseudobulk options ---------------------------------------------------
    pb_group = parser.add_argument_group("pseudobulk options")
    pb_group.add_argument(
        "--pseudobulk",
        metavar="FILE",
        help="Path to pseudobulk results file (optional).",
    )

    # parse arguments
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)
    args = parser.parse_args()

    # load processors
    from preprocessors import deseq2, gsea, pseudobulk

    # load configuration json file
    config = load_config(args.config)

    # run deseq2 module (mandatory!)
    deseq2.run(args.deseq2, config, args.output, write_means=not args.no_means)

    # run gsea module (optional)
    if args.gsea:
        gsea.run(args.gsea, config, args.output)

    # run pseudobulk module (optional)
    if args.pseudobulk:
        pseudobulk.run(args.pseudobulk, config, args.output)


if __name__ == "__main__":
    main()
