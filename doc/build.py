"""Build the standalone RODAS manual with the original INET chapter paths."""
import argparse
import filecmp
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from sphinx.cmd.build import main as sphinx_main

if __package__:
    from .src.tools.render_svg_figures import inline_relative_images
else:
    from src.tools.render_svg_figures import inline_relative_images

DOC = Path(__file__).resolve().parent
ROOT = DOC.parent
REPO = "https://github.com/mgonzalezlopezudc/rodas/tree/main/"
ORIGINAL = "https://github.com/mgonzalezlopezudc/inet/blob/9f3774cc43736e4bdff329a621dab4c388291e67/doc/src/users-guide/"


GUIDES = ("users-guide", "design-guide", "research-guide", "developers-guide",
          "verification-guide", "reference")
EXPERIMENTS = ("ecu", "gateway", "platform")


def experiment_assets(name):
    # Limit staging to source assets so local simulation results stay private.
    for asset in (ROOT / "examples/automotive" / name).iterdir():
        if asset.suffix in {".png", ".csv"} and asset.is_file():
            yield asset


def stage(src, *, on_image=None):
    shutil.copy(DOC / "index.rst", src)
    for variant in ("day", "night"):
        shutil.copy(DOC / "src" / f"rodas-coast-{variant}.webp", src)
    # Keep the plots and downloadable tables beside their owning experiments.
    for name in EXPERIMENTS:
        destination = src / "experiments" / name
        destination.mkdir(parents=True)
        for asset in experiment_assets(name):
            shutil.copy(asset, destination)

    for guide in GUIDES:
        shutil.copytree(DOC / "src" / guide, src / guide)
        # Browsers cannot load external icons inside an SVG shown as an image.
        # Resolve them against the original directory before Sphinx moves the SVG.
        for figure in (DOC / "src" / guide / "figures").rglob("*.svg"):
            staged = src / figure.relative_to(DOC / "src")
            staged.write_text(inline_relative_images(figure.read_text(), figure.parent, on_image=on_image))

    # Keep one Markdown source for repository readers and the developer guide.
    # The test register and audit reports live outside the published manual.
    guide = DOC / "project/guide"
    chapter = src / "developers-guide"

    (chapter / "ch-test-management.md").write_text(test_management_chapter())
    shutil.copy(guide / "test-management.webp", chapter)
    shutil.copy(guide / "test-lifecycle.svg", chapter)

    shutil.copytree(ROOT / "showcases", src / "showcases", symlinks=True, ignore=shutil.ignore_patterns("results"))
    # Sphinx disambiguates identical basenames in worker completion order.
    # Pin the original CAN diagram URLs in the staged copy only.
    can_labs = ("arbitration", "bitstuffing", "coexistence", "errorconfinement",
                "filtering", "isotp", "rtroneshot")
    for index, lab in enumerate(can_labs[1:], start=1):
        page = src / "showcases/can" / lab / "doc/index.rst"
        image = f"media/topology{index}.png"
        (page.parent / "media/topology.png").rename(page.parent / image)
        page.write_text(page.read_text().replace("media/topology.png", image))

    for name in ("README.md", "COMPATIBILITY.md"):
        text = (ROOT / name).read_text()
        text = re.sub(r"\]\((?=(?:examples|tests|showcases|src|doc|plan|_scripts|integrations)/)", "](" + REPO, text)
        (src / name).write_text(text)

    for path in src.rglob("*.rst"):
        path.write_text(rewrite_rst(path.read_text()))


def test_management_chapter():
    guide = DOC / "project/guide"

    def repository_link(match):
        target = (guide / match[1]).resolve().relative_to(ROOT)
        return "](" + REPO + target.as_posix()

    text = (guide / "test-management.md").read_text()
    text = re.sub(r"\]\((\.\./[^)#]+)", repository_link, text)
    # Keep the original chapter bookmark when MyST builds a numbered title.
    text = text.replace("# ", "(how-rodas-verifies-its-models)=\n# 36. ", 1)
    return text


def rewrite_rst(text):
    for chapter, title in (("ch-10base-t1s", "10BASE-T1S"), ("ch-tsn", "Time-Sensitive Networking")):
        text = text.replace(f":doc:`{chapter}`", f"`{title} <{ORIGINAL}{chapter}.rst>`__")
    text = text.replace("https://github.com/inet-framework/inet/tree/master/showcases/", REPO + "showcases/")
    return text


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
        "mib": (150, 300), "llc": (310, 100), "mac": (435, 215),
        "mgmt": (565, 215), "agent": (700, 215), "radio": (285, 340),
    })
    # Bring the antenna connection in from the left, clear of the radio name.
    interface.write_text(interface.read_text().replace(
        'radioIn --> { @display("m=s")', 'radioIn --> { @display("m=w")'))

    visualizer = src / "visualizer/canvas/integrated/IntegratedMultiCanvasVisualizer.ned"
    text = visualizer.read_text()
    for old, new in ((150, 265), (450, 765), (750, 1330)):
        text = text.replace(f'@display("p={old},', f'@display("p={new},')
    visualizer.write_text(text)


def build_api(work, output, inet):
    if not (inet / "src/inet").is_dir() or not (inet / ".project").is_file():
        raise SystemExit(f"INET_ROOT must point to an INET checkout: {inet}")
    neddoc = os.environ.get("OPP_NEDDOC", "opp_neddoc")
    for command in (neddoc, "doxygen", "dot"):
        if not shutil.which(command):
            raise SystemExit(f"Missing documentation tool: {command}")

    reference = work / "inet"
    stage_inet_reference(inet, reference)
    subprocess.run([
        neddoc, "--raster-images", "--no-automatic-hyperlinks", "-r", str(reference),
        "-l", "inet=https://inet.omnetpp.org/docs/4.8/api/types",
        "-o", str(work), str(ROOT),
    ], cwd=ROOT, check=True)
    generated = work / "rodas/doc/neddoc"
    if not (generated / "index.html").is_file():
        raise SystemExit("NED reference was not generated; check the OMNeT++ IDE and display")
    # OMNeT++ emits legacy MSG filenames for external INET links; the INET
    # 4.8 Sphinx reference uses msg-prefixed names with doubled hyphens.
    external = "https://inet.omnetpp.org/docs/4.8/api/types/"
    for page in generated.glob("*.html"):
        text = page.read_text()
        text = re.sub(rf"{re.escape(external)}(inet-[\w-]+)\.html",
                      lambda match: external + "msg-" + match[1].replace("-", "--") + ".html", text)
        # OMNeT++ nests the header in the scrolling content. Material Design
        # Lite requires a direct child for fixed headers and otherwise throws
        # while installing the navigation drawer.
        if '<main class="mdl-layout__content">\n    <header' in text:
            text = text.replace("mdl-layout--fixed-drawer mdl-layout--fixed-header", "mdl-layout--fixed-drawer", 1)
        text = text.replace('<nav id="side-nav"',
                            '<a href="../index.html">RODAS documentation</a><nav id="side-nav"', 1)
        page.write_text(text)
    shutil.copytree(generated, output / "ned")

    warnings = DOC / "_build/cpp-warnings.log"
    env = dict(os.environ, RODAS_DOC_CPP_DIR=str(output / "cpp"), RODAS_DOC_WARNINGS=str(warnings))
    subprocess.run(["doxygen", "doc/Doxyfile"], cwd=ROOT, env=env, check=True)
    if not (output / "cpp/index.html").is_file():
        raise SystemExit("Doxygen did not generate the C++ reference")
    if warnings.exists() and warnings.stat().st_size:
        print(f"Doxygen warnings: {warnings}", flush=True)


def file_stamp(info):
    # Include ctime and inode for same-size edits and restored mtimes.
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("Preview reuse requires regular files")
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_mode]


def scan_tree(files, directory, *, showcases=False):
    if os.path.islink(directory):
        raise ValueError("Preview reuse requires regular directories")
    files[str(directory)] = "directory"
    with os.scandir(directory) as entries:
        for entry in entries:
            if showcases and entry.name == "results":
                continue
            if entry.is_dir(follow_symlinks=False):
                scan_tree(files, entry.path, showcases=showcases)
            else:
                files[entry.path] = file_stamp(entry.stat(follow_symlinks=False))


def preview_inputs():
    files = {}
    for guide in GUIDES:
        scan_tree(files, DOC / "src" / guide)
    scan_tree(files, ROOT / "showcases", showcases=True)
    for name in EXPERIMENTS:
        for asset in experiment_assets(name):
            files[str(asset)] = file_stamp(asset.lstat())
    for path in (Path(__file__), DOC / "src/tools/render_svg_figures.py",
                 DOC / "index.rst", DOC / "src/rodas-coast-day.webp", DOC / "src/rodas-coast-night.webp",
                 DOC / "project/guide/test-management.webp", DOC / "project/guide/test-lifecycle.svg",
                 ROOT / "README.md", ROOT / "COMPATIBILITY.md"):
        files[str(path)] = file_stamp(path.lstat())
    # Repository links depend on resolved paths outside the guide.
    files["test-management"] = test_management_chapter()
    return files


def update_chapters(source, manifest, inputs):
    previous = json.loads(manifest.read_text())
    old = previous["inputs"]
    icons = previous["icons"]
    outputs = {}
    scan_tree(outputs, source)
    if outputs != previous["outputs"] or not isinstance(old, dict) or old.keys() != inputs.keys():
        return False
    if not isinstance(icons, dict) or any(file_stamp(os.lstat(p)) != stamp for p, stamp in icons.items()):
        return False

    # Only existing guide chapters have a one-to-one mapping and no other
    # transforms. Validate the entire change set before replacing any page.
    chapters = {}
    for name, stamp in inputs.items():
        if old[name] == stamp:
            continue
        path = Path(name)
        if path.suffix != ".rst" or not path.is_relative_to(DOC / "src"):
            return False
        target = source / path.relative_to(DOC / "src")
        if str(target) not in outputs:
            return False
        chapters[target] = rewrite_rst(path.read_text())
    if chapters:
        # Sphinx relies on mtimes. A new inode gives edits a fresh timestamp,
        # while a change that rewrites to identical bytes leaves the page alone.
        with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
            for target, content in chapters.items():
                page = Path(tmp) / target.name
                page.write_text(content)
                if not filecmp.cmp(target, page, shallow=False):
                    shutil.copymode(target, page)
                    page.replace(target)
                    outputs[str(target)] = file_stamp(target.stat())
        previous["inputs"] = inputs
        previous["outputs"] = outputs
        manifest.write_text(json.dumps(previous))
    return True


def stage_preview(work, source, output, doctrees):
    # build.py and the SVG inliner are part of the input snapshot so any
    # change to the transformation rules invalidates earlier previews.
    manifest = work / "staging.json"
    try:
        inputs = preview_inputs()
    except (OSError, ValueError):
        inputs = None
    if inputs is not None and manifest.is_file() and source.is_dir():
        try:
            if update_chapters(source, manifest, inputs):
                return
        except (OSError, ValueError, TypeError, KeyError):
            # Missing dependencies or an unreadable manifest require a full stage.
            pass
    manifest.unlink(missing_ok=True)
    icons = {}

    def record_icon(path):
        icons[path] = file_stamp(os.stat(path))

    with tempfile.TemporaryDirectory(dir=work) as tmp:
        staged = Path(tmp) / "source"
        staged.mkdir()
        stage(staged, on_image=record_icon)
        if source.exists():
            for page in staged.rglob("*"):
                if page.is_symlink() or not page.is_file():
                    continue
                old = source / page.relative_to(staged)
                if old.is_file() and not old.is_symlink() and filecmp.cmp(old, page, shallow=False):
                    shutil.copystat(old, page)
                else:
                    # copytree can preserve an older mtime on a replaced figure.
                    page.touch()
            # Sphinx leaves obsolete pages in the output after a rename.
            if any(not (staged / p.relative_to(source)).exists() for p in source.rglob("*") if p.is_file()):
                if output.exists():
                    shutil.rmtree(output)
                if doctrees.exists():
                    shutil.rmtree(doctrees)
            shutil.rmtree(source)
        staged.rename(source)
    if inputs is not None:
        outputs = {}
        scan_tree(outputs, source)
        manifest.write_text(json.dumps(dict(inputs=inputs, outputs=outputs, icons=icons)))


def preview(work):
    source = work / "source"
    output = work / "html"
    doctrees = work / "doctrees"
    work.mkdir(parents=True, exist_ok=True)
    stage_preview(work, source, output, doctrees)
    status = main_sphinx_build(source, output, doctrees)
    if status:
        # A warning may only appear while reading a changed page.
        shutil.rmtree(doctrees, ignore_errors=True)
        return status
    print(f"Open {output / 'index.html'}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Build the RODAS manual and API references")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="update a separate incremental manual preview")
    mode.add_argument("--manual-only", action="store_true", help="skip NED and C++ API generation")
    args = parser.parse_args()
    if args.preview:
        return preview(DOC / "_build/preview")
    output = DOC / "_build/html"
    output.parent.mkdir(parents=True, exist_ok=True)
    inet = Path(os.environ.get("INET_ROOT", ROOT.parent / "inet")).resolve()
    with tempfile.TemporaryDirectory(prefix="rodas-doc-") as tmp:
        work = Path(tmp)
        source = work / "source"
        source.mkdir()
        stage(source)
        result = work / "html"
        status = main_sphinx_build(source, result, work / "doctrees")
        if status:
            return status
        if not args.manual_only:
            build_api(work, result, inet)
        if output.exists():
            shutil.rmtree(output)
        shutil.move(result, output)
    print(f"Open {output / 'index.html'}")
    return 0


def main_sphinx_build(source, output, doctrees):
    status = sphinx_main(["-W", "-j", "4", "-d", str(doctrees), "-c", str(DOC), str(source), str(output)])
    if status:
        return status

    # The book and Qtenv use the same illustrations for physical devices.
    icons = output / "_static" / "devices"
    icons.mkdir(exist_ok=True)
    for icon in (ROOT / "images/automotive/realistic").glob("*_vl.png"):
        shutil.copyfile(icon, icons / icon.name)

    for name in ("brake_actuator", "itsg5_interface", "its_denm", "btp", "geonetworking",
                 "can_bus", "can_mac", "can_phy", "can_queue", "flexray_star", "sumo_manager"):
        shutil.copyfile(ROOT / "images/rodas" / f"{name}_vl.png", icons / f"{name}_vl.png")

    # Keep direct links from the first edition working after replacing
    # these illustrations with diagrams that reflow with the text.
    shutil.copyfile(source / "showcases/automotive/communications/doc/media/priority.svg",
                    output / "_images/priority.svg")
    shutil.copyfile(source / "showcases/flexray/workloads/doc/phase.svg",
                    output / "_images/phase.svg")
    for name in (
        "automotive_ee_evolution.png",
        "automotive_ethernet_phy_comparison.png",
        "automotive_ethernet_tsn.png",
        "automotive_gateway_ecu_platform.png",
        "automotive_latency_budget.png",
        "automotive_protocol_landscape.svg",
        "automotive_signal_packing_and_gateway.png",
        "automotive_signal_packing_and_gateway.svg",
        "can_arbitration_and_generations.png",
        "can_architecture.svg",
        "can_bit_timing_and_stuffing.png",
        "can_error_states.png",
        "can_frame_and_j1939.svg",
        "can_isotp_sequence.png",
        "dev_can_pipeline.svg",
        "dev_can_state_machines.svg",
        "dev_flexray_architecture.svg",
        "dev_flexray_poc_states.png",
        "dev_itsg5_architecture.svg",
        "dev_sumo_classes.png",
        "dev_sumo_step_sequence.svg",
        "flexray_clock_sync_ftm.png",
        "flexray_cycle_timing.png",
        "flexray_topologies.png",
        "flexray_ttd_startup.png",
        "itsg5_dcc_mechanism.png",
        "itsg5_edca_and_v2x_channels.svg",
        "itsg5_geobroadcast_forwarding.png",
        "itsg5_ofdm_doppler_and_cam.png",
        "itsg5_stack.png",
        "lin_sync_and_voltage.png",
        "lin_topology_and_frame.png",
        "someip_architecture_and_sd.png",
        "someip_patterns_and_sd_phases.png",
        "sumo_architecture.svg",
        "sumo_coords_and_carfollowing.svg",
        "sumo_step_quantization.png",
    ):
        guide = "developers-guide" if name.startswith("dev_") else "users-guide"
        shutil.copyfile(source / guide / "figures" / name, output / "_images" / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
