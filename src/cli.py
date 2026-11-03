from pathlib import Path


def default_config_path() -> Path:
    """Prefer a project-local template, falling back to the installed one."""
    project_template = Path.cwd() / "config" / "template.json"
    if project_template.is_file():
        return project_template

    return Path(__file__).resolve().parents[1] / "config" / "template.json"
