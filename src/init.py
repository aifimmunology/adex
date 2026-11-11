import argparse
import json
import shutil
import sys
from importlib.metadata import version
from pathlib import Path

import assets

from src.cli import default_config_path

# Packaged markdown template -> file name created in the output directory.
MARKDOWN_TEMPLATES = {
    "template_help_page.md": "help_page.md",
    "template_startup_modal.md": "startup_modal.md",
    "template_covariate_help.md": "covariate-help.md",
}

CONFIG_FILENAME = "template.json"

# Packaged example dataset copied next to the generated config.
DATA_FILENAME = "deseq2-sound-life-wb-rna-seq-all-differential-results.csv.gz"

# Config key under app.modules -> generated markdown file it should point to.
MODULE_CONTENT_KEYS = {
    "help_page_content": "help_page.md",
    "startup_modal_content": "startup_modal.md",
    "covariate_help": "covariate-help.md",
}


def packaged_markdown_dir() -> Path:
    return Path(assets.__file__).resolve().parent / "markdown"


def packaged_data_dir() -> Path:
    return Path(assets.__file__).resolve().parent / "data"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Initialize an ADEX project by generating a template help page "
            "(help_page.md), startup modal message (startup_modal.md), "
            "covariate help (covariate-help.md), configuration file "
            "(template.json), and a bundled example dataset "
            f"({DATA_FILENAME})."
        )
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {version('ADEX')}")
    parser.add_argument(
        "-d",
        "--dir",
        default=".",
        help="Directory where template files are created. Defaults to the current working directory.",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Overwrite existing files in the output directory.",
    )
    parser.add_argument(
        "--no-data",
        action="store_true",
        help="Do not copy the bundled example dataset to the output directory.",
    )
    args = parser.parse_args()

    out_dir = Path(args.dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    markdown_dir = packaged_markdown_dir()
    targets = {
        markdown_dir / source: out_dir / destination
        for source, destination in MARKDOWN_TEMPLATES.items()
    }
    if not args.no_data:
        targets[packaged_data_dir() / DATA_FILENAME] = out_dir / DATA_FILENAME
    config_source = default_config_path()
    config_target = out_dir / CONFIG_FILENAME

    existing = [t for t in [*targets.values(), config_target] if t.exists()]
    if existing and not args.force:
        names = ", ".join(str(t) for t in existing)
        sys.exit(f"Refusing to overwrite existing files: {names}. Use --force to overwrite.")

    for source, destination in targets.items():
        shutil.copyfile(source, destination)

    shutil.copyfile(config_source, config_target)

    # Point the config's markdown and dataset entries at the files generated above.
    with open(config_target) as f:
        config = json.load(f)
    modules = config.get("app", {}).get("modules", {})
    for key, filename in MODULE_CONTENT_KEYS.items():
        if key in modules:
            modules[key] = str(out_dir / filename)
    differential = config.get("adex", {}).get("preprocess", {}).get("differential", {})
    if not args.no_data and "file" in differential:
        differential["file"] = str(out_dir / DATA_FILENAME)
    with open(config_target, "w") as f:
        json.dump(config, f, indent=4)
        f.write("\n")

    print("Created adex config file")
    print(f"    {config_target}")
    print()
    print("Created adex supporting files")
    for destination in MARKDOWN_TEMPLATES.values():
        print(f"    {out_dir / destination}")
    if not args.no_data:
        print()
        print("Created example datasets")
        print(f"    {out_dir / DATA_FILENAME}")


if __name__ == "__main__":
    main()
