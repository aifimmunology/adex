import os
import argparse
import json

import hisepy as hp

# define constants
APPLICATION_DIRS = [".adex", "assets", "callbacks", "components", "config", "src", "ui"]
APPLICATION_FILES = ["app.py", "pixi.lock", "pixi.toml", "preprocess.py", "pyproject.toml", "template.json", "README.md", "uv.lock"]
PNG_IMAGE = "assets/images/screenshot.png"

PROJECT_DIRECTORY = os.getcwd().split("/")[-1]
MOUNT_PATH = f"/home/workspace/{PROJECT_DIRECTORY}-mount"

BUILD_TEMPLATE_NAME = "dash"
BUILD_TEMPLATE_MAJOR_VERSION = 3
BUILD_TEMPLATE_MINOR_VERSION = 4

def load_config(config_path):
    """Load configuration from JSON file."""
    with open(config_path, 'r') as f:
        return json.load(f)


def main():

    # Set up argument parser --------------------------------------------------
    parser = argparse.ArgumentParser(
        description='Deploy visualization app using configuration file'
    )
    parser.add_argument(
        '--config',
        type=str,
        default='config/template.json',
        help='Path to JSON configuration file (default: config/template.json)'
    )

    parser.add_argument(
        '--hise',
        type=str,
        default='config/hise.json',
        help='Deploy app to HISE (default: config/hise.json)'
    )

    args = parser.parse_args()

    # Load and extract data from config ---------------------------------------
    if not args.config:
        exit("ERROR: provide a configuration file for your application.")
    if not args.hise:
        exit("ERROR: provide a configuration file for HISE deployment.")
    
    config = load_config(args.config)
    hise_config = load_config(args.hise)

    app_title = config.get('app').get('app_title')
    version = hise_config.get('version')
    deploy_title = f"{app_title} [{version}]"
    uuid = hise_config.get('uuid')
    study_space_id = hise_config.get('study_space_id')
    app_description = hise_config.get('app_description')

    # download data -----------------------------------------------------------
    try:
        download = hp.cache_files(uuid)
    except Exception as e:
        print("Download step failed!")
        print(e)
        exit(1)

    # deploy ------------------------------------------------------------------
    result = hp.save_visualization_app(

        title=deploy_title,
        application_files=APPLICATION_FILES,
        application_dirs=APPLICATION_DIRS,
        description=app_description,
        png_image=PNG_IMAGE,

        data_mount_path=MOUNT_PATH,
        data_source_file_ids=uuid,

        study_space_id=study_space_id,

        build_template_name=BUILD_TEMPLATE_NAME,
        build_template_parameters={
            'app_filepath': os.path.abspath("app.py"),
            'requirements_filepath': os.path.abspath("pixi.toml"),
        },
        build_template_major_version=BUILD_TEMPLATE_MAJOR_VERSION,
        build_template_minor_version=BUILD_TEMPLATE_MINOR_VERSION,
        infer_build_template_arguments=False

    )
    print(f"Deployment result: {result}")
    
    # bump version and overwrite current value --------------------------------
    major, minor, _patch = map(int, version.split("."))
    hise_config['version'] = f"{major}.{minor + 1}.0"

    with open(args.hise, "w") as f:
        json.dump(hise_config, f, indent=4)
        f.write("\n")

if __name__ == '__main__':
    main()