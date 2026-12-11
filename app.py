"""
app.py is a template for Allen Institute members to quickly, 
efficiently, and uniformly develop Dash apps
"""

import argparse
from importlib.metadata import version
from pathlib import Path

from dash import Dash
from preprocess import GLOBAL_DELIMITER

import dash_ag_grid as dag

import assets
import src.app as adm

from components.create_deg_components import create_deg_components
from ui.create_deg_layout import create_deg_layout
from callbacks.create_deg_callbacks import create_deg_callbacks
from callbacks.create_url_state_callbacks import create_url_state_callbacks


STYLESHEETS = [
    "https://storage.googleapis.com/aifi-static-assets/hise-style.css",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.6/dist/css/bootstrap.min.css",
    dag.themes.BASE,
    dag.themes.ALPINE,
    "/assets/css/dbc.min.css",
    "/assets/css/sidebar.css",
    "/assets/css/markdown.css",
    "/assets/css/startup_modal.css",
    "/assets/css/layout.css",
]


def resolve_packaged_markdown_paths(modules: object, assets_dir: Path) -> None:
    for markdown_key in ("help_page_content", "startup_modal_content", "covariate_help"):
        markdown_file = getattr(modules, markdown_key, None)
        if not isinstance(markdown_file, str) or not markdown_file:
            continue

        markdown_path = Path(markdown_file)
        if not markdown_path.is_absolute() and not markdown_path.is_file():
            packaged_path = assets_dir.parent / markdown_path
            if packaged_path.is_file():
                setattr(modules, markdown_key, str(packaged_path))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run the ADEX dashboard. By default, uses template.json "
            "in the current directory. Run adex-init to create it."
        )
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {version('ADEX')}")
    parser.add_argument("-c", "--config", default="template.json", help="Path to an ADEX-compatible JSON configuration file (default: template.json in the current directory).")
    parser.add_argument("-s", "--schema", help="Path to a JSON schema to validate configuration against.")
    args = parser.parse_args()

    assets_dir = Path(assets.__file__).resolve().parent
    config = adm.ConfigSingleton(
        config_file=args.config,
        schema_file=args.schema,
    )
    resolve_packaged_markdown_paths(config.app.modules, assets_dir)

    app = Dash(
        name=config.app.app_title,
        external_stylesheets=STYLESHEETS,
        assets_folder=str(assets_dir),
        update_title="",
        compress=True,
    )
    app._favicon = "images/AI_lens_black.svg"

    deg_components = create_deg_components(config, delimiter=GLOBAL_DELIMITER)
    app.layout = create_deg_layout(
        config,
        components=deg_components,
        delimiter=GLOBAL_DELIMITER,
    )
    create_deg_callbacks(
        config,
        components=deg_components,
        delimiter=GLOBAL_DELIMITER,
    )
    create_url_state_callbacks(components=deg_components)

    app.run(host="0.0.0.0", port=8050, debug=False)


if __name__ == "__main__":
    main()
