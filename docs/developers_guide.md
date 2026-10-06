# Developer's Guide

This section is intended for contributors and maintainers working on the ADEX project.

## Project structure

The repository contains the core documentation, app entry points, and analysis pipeline components.

- `docs/` contains the Sphinx source files and site configuration.
- `build/` contains the generated HTML site.
- `app.py` and related app files define the runtime interface.
- `src/` contains reusable project logic and mediator components.

## Local development

1. Install project dependencies using Pixi.
2. Run the documentation server for live preview.
3. Make changes in the source files.
4. Rebuild the HTML site when needed.

## Documentation workflow

- Edit Markdown or reStructuredText source files under `docs/`.
- Keep page names descriptive and consistent.
- Add to the toctree when creating a new section.
- Validate that the generated HTML renders properly.

## Recommended practices

- Keep examples concise and reproducible.
- Use clear headings and section names.
- Document configuration and assumptions.
- Prefer small, testable changes.

## Common commands

```bash
pixi run -e dev sphinx-build -E -a -b html docs build
pixi run -e dev autobuild
```
