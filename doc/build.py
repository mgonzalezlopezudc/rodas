"""Build the standalone RODAS manual with the original INET chapter paths."""
import re
import shutil
import tempfile
from pathlib import Path

from sphinx.cmd.build import main

DOC = Path(__file__).resolve().parent
ROOT = DOC.parent
REPO = "https://github.com/mgonzalezlopezudc/rodas/tree/main/"
ORIGINAL = "https://github.com/mgonzalezlopezudc/inet/blob/9f3774cc43736e4bdff329a621dab4c388291e67/doc/src/users-guide/"


def stage(src):
    shutil.copy(DOC / "index.rst", src)
    for guide in ("users-guide", "developers-guide"):
        shutil.copytree(DOC / "src" / guide, src / guide)
    shutil.copytree(ROOT / "showcases", src / "showcases", symlinks=True, ignore=shutil.ignore_patterns("results"))
    for name in ("README.md", "COMPATIBILITY.md"):
        text = (ROOT / name).read_text()
        text = re.sub(r"\]\((?=(?:examples|tests|showcases|src|doc)/)", "](" + REPO, text)
        (src / name).write_text(text)

    for path in src.rglob("*.rst"):
        text = path.read_text()
        for chapter, title in (("ch-10base-t1s", "10BASE-T1S"), ("ch-tsn", "Time-Sensitive Networking")):
            text = text.replace(f":doc:`{chapter}`", f"`{title} <{ORIGINAL}{chapter}.rst>`__")
        text = text.replace("https://github.com/inet-framework/inet/tree/master/showcases/", REPO + "showcases/")
        # Some generated plots were never included in the original branch.
        for figure in re.finditer(r"^\.\. figure:: (media/.*\.png)\n(?:   :.*\n)+", text, re.M):
            if not (path.parent / figure[1]).exists():
                text = text.replace(figure[0], ".. admonition:: Figure unavailable in this distribution\n")
        path.write_text(text)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp))
        output = DOC / "_build/html"
        if output.exists():
            shutil.rmtree(output)
        raise SystemExit(main(["-W", "-j", "4", "-d", tmp + "/.cache", "-c", str(DOC), tmp, str(output)]))
