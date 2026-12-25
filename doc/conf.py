from docutils import nodes
from pygments.lexers.special import TextLexer
from docutils.parsers.rst.roles import GenericRole

project = "RODAS"
extensions = ["myst_parser", "sphinx.ext.githubpages"]
myst_heading_anchors = 3
html_theme = "furo"
html_title = "RODAS documentation"
html_logo = "src/rodas-emblem.svg"
html_static_path = ["_static"]
html_css_files = ["rodas-layout.css"]
html_js_files = ["rodas-layout.js"]
templates_path = ["_templates"]
html_theme_options = {
    "announcement": 'The guides and showcases describe the original INET branch. '
                    '<a href="https://mgonzalezlopezudc.github.io/rodas/COMPATIBILITY.html">'
                    'Check standalone RODAS compatibility</a> before running examples.',
}
exclude_patterns = ["showcases/**/*.md"]


def setup(app):
    app.add_lexer("ned", TextLexer)
    for role in ("ned", "cpp", "par", "msg", "fun", "gate"):
        app.add_role(role, GenericRole(role, nodes.literal))
