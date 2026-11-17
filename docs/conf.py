# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

from pygments.lexer import bygroups, inherit
from pygments.lexers import BashLexer
from pygments.token import Name, Operator, Text


class CommandBashLexer(BashLexer):
    tokens = {
        'root': [
            (
                r'^([ \t]*)((?:&&|\|\|)[ \t]+)?([A-Za-z_][\w.-]*)(?=[ \t]|\n|$)',
                bygroups(Text, Operator, Name.Function),
            ),
            (r'[ \t]+|\n', Text.Whitespace),
            inherit,
        ],
    }


def setup(app):
    app.add_lexer('bash', CommandBashLexer)


# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'ADEX'
copyright = '2026, Garth Kong, Lucas Graybuck'
author = 'Garth Kong, Lucas Graybuck'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_design",
]

myst_enable_extensions = ["colon_fence"]
myst_heading_anchors = 3

templates_path = ['_templates']
exclude_patterns = []

source_suffix = {
    '.rst': 'restructuredtext',
    '.txt': 'markdown',
    '.md': 'markdown',
}

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_title="ADEX: Allen Differential Expression eXplorer"
html_theme = 'breeze'
html_theme_options = {
    'header_tabs': False,
    "light_logo": "AI_lens_black.svg",
    "dark_logo": "AI_lens_white.svg",
}
html_static_path = ['_static']
html_css_files = [
    'custom.css',
]
html_favicon = "_static/AI_lens_white.svg"