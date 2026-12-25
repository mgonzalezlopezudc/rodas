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
    shutil.copy(DOC / "src" / "rodas-connected-traffic.svg", src)
    for guide in ("users-guide", "developers-guide"):
        shutil.copytree(DOC / "src" / guide, src / guide)
    shutil.copytree(ROOT / "showcases", src / "showcases", symlinks=True, ignore=shutil.ignore_patterns("results"))
    for name in ("README.md", "COMPATIBILITY.md"):
        text = (ROOT / name).read_text()
        text = re.sub(r"\]\((?=(?:examples|tests|showcases|src|doc|_scripts)/)", "](" + REPO, text)
        (src / name).write_text(text)

    for path in src.rglob("*.rst"):
        text = path.read_text()
        for chapter, title in (("ch-10base-t1s", "10BASE-T1S"), ("ch-tsn", "Time-Sensitive Networking")):
            text = text.replace(f":doc:`{chapter}`", f"`{title} <{ORIGINAL}{chapter}.rst>`__")
        text = text.replace("https://github.com/inet-framework/inet/tree/master/showcases/", REPO + "showcases/")
        path.write_text(text)


def stage_inet_reference(inet, reference):
    # Resolve all documented types independently of INET's selected features.
    reference.mkdir()
    shutil.copy(inet / ".project", reference)
    (reference / ".nedfolders").write_text("src\n")
    (reference / "images").symlink_to(inet / "images", target_is_directory=True)
    for source in (inet / "src").rglob("*"):
        if source.suffix in (".ned", ".msg") and source.is_file():
            target = reference / source.relative_to(inet)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)

    # NED diagrams include every optional interface and print full vector
    # expressions. Derived modules cannot reposition inherited submodules.
    # Space them out only in the temporary reference used by opp_neddoc.
    src = reference / "src/inet"

    def position_submodules(path, positions):
        text = path.read_text()
        for name, (x, y) in positions.items():
            pattern = rf'(^ +{name}(?:\[.*?\])?: .*?\{{[^{{}}]*?@display\("p=)\d+,\d+'
            text = re.sub(pattern, rf'\g<1>{x},{y}', text, flags=re.MULTILINE)
        path.write_text(text)

    position_submodules(src / "node/base/LinkLayerNodeBase.ned", {
        "ppp": (325, 1000), "wlan": (495, 1000), "lo": (670, 1000),
        "eth": (815, 1000), "tun": (965, 1000), "virt": (1140, 1000),
    })
    position_submodules(src / "networklayer/common/NetworkInterface.ned", {
        "pcapRecorder": (150, 100), "clock": (150, 200),
    })
    # Keep the bidirectional connections clear of the LLC and MAC names.
    interface = src / "linklayer/ieee80211/Ieee80211Interface.ned"
    position_submodules(interface, {
        "mib": (150, 300), "llc": (315, 100), "mac": (445, 235),
        "mgmt": (575, 235), "agent": (700, 235), "radio": (240, 400),
    })
    # Bring the antenna connection in from the left, clear of the radio name.
    interface.write_text(interface.read_text().replace(
        'radioIn --> { @display("m=s")', 'radioIn --> { @display("m=w")'))

    visualizer = src / "visualizer/canvas/integrated/IntegratedMultiCanvasVisualizer.ned"
    text = visualizer.read_text()
    for old, new in ((150, 265), (450, 765), (750, 1330)):
        text = text.replace(f'@display("p={old},', f'@display("p={new},')
    visualizer.write_text(text)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp))
        output = DOC / "_build/html"
        if output.exists():
            shutil.rmtree(output)
        raise SystemExit(main(["-W", "-j", "4", "-d", tmp + "/.cache", "-c", str(DOC), tmp, str(output)]))
