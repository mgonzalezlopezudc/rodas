from pathlib import Path

from docutils import nodes
from furo.navigation import get_navigation_tree
from pygments.lexers.special import TextLexer
from docutils.parsers.rst.roles import GenericRole

project = "RODAS"
extensions = ["myst_parser", "sphinx.ext.githubpages"]
myst_heading_anchors = 3
html_theme = "furo"
html_title = "RODAS documentation"
html_logo = "src/rodas-emblem.svg"
html_static_path = ["_static"]
html_css_files = ["rodas-layout.css", "rodas-diagrams.css"]
html_js_files = ["rodas-layout.js", "rodas-diagrams.js"]
templates_path = ["_templates"]
exclude_patterns = ["showcases/**/*.md"]


def add_section_navigation(app, pagename, templatename, context, doctree):
    """Include page headings in Furo's expandable navigation tree."""
    if "toctree" in context:
        tree = context["toctree"](collapse=False, titles_only=False, maxdepth=-1, includehidden=True)
        context["furo_navigation_tree"] = get_navigation_tree(tree)


def link_full_size_figures(app, doctree):
    """Let Sphinx link unsized diagrams to the original for close inspection."""
    for image in doctree.findall(nodes.image):
        if (image.parent and not isinstance(image.parent, nodes.reference)
                and not any(key in image for key in ("width", "height", "scale"))
                and "no-scaled-link" not in image["classes"]):
            image["width"] = "100%"


def diagram_sources(app, pagename, templatename, context, doctree):
    """Expose the page's vector diagrams to the book theme, including offline."""
    if doctree is None:
        return
    context["diagram_sources"] = {
        filename: (Path(app.srcdir) / uri).read_text()
        for uri, (documents, filename) in app.env.images.items()
        if pagename in documents and filename.endswith(".svg")
        and filename != "automotive_icon_legend.svg"
    }


def setup(app):
    app.connect("html-page-context", diagram_sources)
    app.connect("doctree-read", link_full_size_figures)
    app.connect("html-page-context", add_section_navigation, priority=600)
    app.add_lexer("ned", TextLexer)
    for role in ("ned", "cpp", "par", "msg", "fun", "gate"):
        app.add_role(role, GenericRole(role, nodes.literal))
