"""Prepare a complete manual for GitHub Pages without changing the local build."""

import argparse
import re
import shutil
from pathlib import Path


def redirect_script_load(script, assignment, prefix):
    # Both generators load navigation data on demand. Doxygen also loads
    # search indexes this way. Keep result links relative to the HTML page.
    text = script.read_text()
    if text.count(assignment) != 1:
        raise ValueError(f"Check the generated script loader in {script}")
    script.write_text(text.replace(assignment, f"{assignment}'{prefix}' + "))


def stage_reference(site, name):
    pages = site / name
    assets = site / "_static" / name
    prefix = f"../_static/{name}/"

    def asset_link(match):
        attribute, url = match.groups()
        return f'{attribute}"{prefix}{url}"' if (assets / url).is_file() else match[0]

    # Keep existing API page URLs and anchors. Stylesheets, scripts and
    # diagrams share the same directory structure beneath Sphinx's _static.
    pages.rename(assets)
    pages.mkdir()
    for page in assets.glob("*.html"):
        text = re.sub(r'\b(src=|href=|data=)"([\w./-]+\.(?:png|svg|css|js))"', asset_link, page.read_text())
        (pages / page.name).write_text(text)
        page.unlink()

    redirect_script_load(assets / "navtree.js", "script.src = ", prefix)
    if name == "cpp":
        redirect_script_load(assets / "search/search.js", "scriptTag.src = ", prefix)
        # A graph opened on its own still links back to the class pages.
        for diagram in assets.glob("*.svg"):
            diagram.write_text(re.sub(r'(xlink:href=")([\w.-]+\.html)', r'\1../../cpp/\2', diagram.read_text()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory for the publication")
    args = parser.parse_args()
    source = Path(__file__).parent / "_build/html"
    for file in (".nojekyll", ".buildinfo", "index.html", "ned/index.html", "cpp/index.html"):
        if not (source / file).is_file():
            parser.error(f"Missing {file}. Run make docs first.")
    shutil.copytree(source, args.destination)
    for name in ("ned", "cpp"):
        stage_reference(args.destination, name)


if __name__ == "__main__":
    main()
