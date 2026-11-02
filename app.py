"""
app.py is a template for Allen Institute members to quickly, 
efficiently, and uniformly develop Dash apps
"""

import argparse
import sys
from pathlib import Path

from dash import Dash
from preprocess import GLOBAL_DELIMITER

# Use local source tree so allen_dash_modules can be imported without installation.
PROJECT_ROOT = Path(__file__).resolve().parent
ADM_SRC = PROJECT_ROOT / "libs" / "allen_dash_modules" / "src"
if str(ADM_SRC) not in sys.path:
    sys.path.insert(0, str(ADM_SRC))

import allen_dash_modules as adm

from components.create_deg_components import create_deg_components
from ui.create_deg_layout import create_deg_layout
from callbacks.create_deg_callbacks import create_deg_callbacks

# parse arguments
parser = argparse.ArgumentParser(
    description=
"""
Allen Dash Modules (ADM) is a package that helps developers at the Allen Institute write Dash apps
more efficiently and generalizes their Dash apps to multiple datasets.
"""
)
parser.add_argument("-c", "--config", required=False, help="Path to an ADM-compatible JSON configuration file.", default="config/template.json")
parser.add_argument("-s", "--schema", required=False, help="Path to a JSON schema to validate configuration against.")
parser = parser.parse_args()

STYLESHEETS = [
    "https://storage.googleapis.com/aifi-static-assets/hise-style.css",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.3.6/dist/css/bootstrap.min.css",
    "assets/css/dbc.min.css",
    "assets/css/sidebar.css",
    "assets/css/markdown.css",
    "assets/css/startup_modal.css",
    "assets/css/layout.css"
]

# run program
if __name__=='__main__':

    # create configuration singleton
    config = adm.ConfigSingleton(
        config_file=parser.config,
        schema_file=parser.schema
    )

    # initiate dash app here
    app = Dash(
        name=config.app.app_title,
        external_stylesheets=STYLESHEETS,
        update_title="",
        compress=True
    )
    app._favicon = "images/AI_lens_black.svg"

    # 1. create deg components
    deg_components = create_deg_components(config, delimiter=GLOBAL_DELIMITER)

    # 2. define app layout with deg components
    app.layout = create_deg_layout(
        config,
        components=deg_components,
        delimiter=GLOBAL_DELIMITER,
    )

    # 3. define deg callbacks with deg components
    create_deg_callbacks(
        config,
        components=deg_components,
        delimiter=GLOBAL_DELIMITER,
    )

    app.run(host='0.0.0.0', port=8050, debug=False)
