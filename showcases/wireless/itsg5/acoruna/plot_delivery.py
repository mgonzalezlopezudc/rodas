"""Plot the sites that accepted each CAM in run 0 of the A Coruña showcase."""

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib
import numpy as np
from omnetpp.scave import results

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK = "#18364a"
TEAL = "#00766e"
ORANGE = "#b84416"
COLORS = [INK, TEAL, ORANGE, "#7550b8"]
SITES = ("stop186", "stop526")


def read_run(directory, config):
    results.set_inputs([str(directory / config / f"{config}-#0.{ext}") for ext in ("sca", "vec")])
    data = results.get_vectors(
        'name =~ "east:*" OR name =~ "north:*" OR name =~ "camTransmitted:*" OR name =~ "camReceived:*"',
        include_runattrs=True,
    )
    if set(data.configname) != {config} or set(data.runnumber) != {"0"} or data.runID.nunique() != 1:
        raise ValueError(f"Expected {config} run 0")

    def vector(module, name):
        rows = data[(data.module == "ItsG5Coruna." + module) & data.name.str.startswith(name + ":")]
        if len(rows) != 1:
            raise ValueError(f"Expected one {module} {name} series in {config}")
        return rows.iloc[0]

    east = vector("vehicle[0]", "east")
    north = vector("vehicle[0]", "north")
    tx = vector("vehicle[0].cam", "camTransmitted").vectime
    if not np.array_equal(east.vectime, north.vectime) or len(tx) == 0 or tx[0] < east.vectime[0]:
        raise ValueError("Incomplete vehicle trajectory or transmission record")
    trajectory = np.column_stack((east.vectime, east.vecvalue, north.vecvalue))
    if np.any(np.diff(tx) < 0.001):
        raise ValueError("CAM transmission intervals overlap the 1 ms matching window")
    positions = results.get_parameters('module =~ "**.stop*.mobility" AND (name =~ initialX OR name =~ initialY)')
    if set(positions.runID) != set(data.runID):
        raise ValueError("The station parameters and vectors come from different runs")
    coordinates = positions.pivot(index="module", columns="name", values="value")
    sites = coordinates.loc[[f"ItsG5Coruna.{site}.mobility" for site in SITES], ["initialX", "initialY"]]
    sites = sites.map(lambda value: float(value.removesuffix("m"))).to_numpy()
    heard = np.zeros(len(tx), dtype=int)
    for bit, site in enumerate(SITES):
        rx = vector(site + ".cam", "camReceived").vectime
        # One sender, at least 100 ms between CAMs and sub-ms on-air delivery.
        indices = np.searchsorted(tx, rx, side="right") - 1
        if np.any(indices < 0) or np.any(rx - tx[indices] >= 0.001) or len(np.unique(indices)) != len(rx):
            raise ValueError(f"Cannot uniquely match {site} receptions to this car")
        heard[indices] |= 1 << bit
    print(f"{config}  {len(tx)} sent, {np.count_nonzero(heard & 1)} at 186, "
          f"{np.count_nonzero(heard & 2)} at 526, {np.count_nonzero(heard)} at either")
    return trajectory, tx, sites, heard


def plot(directory):
    reference, reference_tx, reference_sites, _ = read_run(directory, "FreeSpace")
    trajectory, tx, sites, heard = read_run(directory, "Buildings")
    if (not np.array_equal(reference, trajectory) or not np.array_equal(reference_tx, tx)
            or not np.array_equal(reference_sites, sites)):
        raise ValueError("The configurations differ in positions or CAM transmission times")
    # SUMO poses are held until the next step. Interpolation would move the antenna.
    points = trajectory[np.searchsorted(trajectory[:, 0], tx, side="right") - 1, 1:]

    fig = plt.figure(figsize=(10.5, 7.3), facecolor="white")
    ax = fig.add_axes([0.03, 0.275, 0.94, 0.625])
    ax.set(aspect="equal", xlim=(-240, 90), ylim=(-113, 70))
    ax.axis("off")
    for obj in ET.parse("buildings.xml").iter("object"):
        xy = np.array(obj.get("shape").split()[2:], dtype=float).reshape(-1, 2)
        fill = "#f4cd76" if obj.get("id") == "761852918" else "#e1e9ed"
        ax.fill(*xy.T, color=fill, edgecolor="white", lw=0.6)
    for lane in ET.parse("coruna.net.xml").iter("lane"):
        xy = np.fromstring(lane.get("shape").replace(",", " "), sep=" ").reshape(-1, 2)
        ax.plot(*xy.T, color="#c0cdd3", lw=3, solid_capstyle="round")

    ax.plot(*trajectory[:, 1:].T, color="white", lw=7)
    ax.plot(*trajectory[:, 1:].T, color=INK, lw=1)
    ax.scatter(*points.T, c=np.take(COLORS, heard), s=30, edgecolor="white", linewidth=0.45, zorder=4)
    # Show the straight path of one CAM during the gap by number 24.
    example = points[np.argmin(abs(tx - 11.6))]
    ax.plot(*np.array([example, sites[0]]).T, ls="--", color=INK, lw=1.2, zorder=3)
    ax.annotate("No. 24", (-124, -7), (-113, -52), color=INK, weight="bold",
                arrowprops=dict(arrowstyle="->", color=INK), zorder=5)
    for (x, y), label, color, offset in [(sites[0], "186", TEAL, (-10, 23)),
                                        (sites[1], "526", ORANGE, (26, -6))]:
        ax.scatter(x, y, marker="D", s=88, color=color, edgecolor="white", lw=1.5, zorder=5)
        ax.annotate(label, (x, y), offset, textcoords="offset points", color=color, weight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-", color=color, shrinkB=7), zorder=6)
    ax.text(-233, 34, "Av. de Rubine  →", weight="bold", color=INK)
    ax.text(-134, 43, "Praza de Pontevedra", weight="bold", color=INK)
    ax.text(16, -100, "Juana de Vega", rotation=-57, weight="bold", color=INK)
    ax.plot([-231, -181], [-96, -96], color=INK, lw=2)
    ax.text(-206, -92, "50 m", color=INK, ha="center", size=9)
    ax.text(83, 61, "N ↑", ha="right", color=INK, weight="bold")
    fig.text(0.055, 0.957, "Which receivers heard the car?", color=INK, size=17, weight="bold")
    for i, label in enumerate(["186 only", "526 only", "Both", "Neither"]):
        code = (i + 1) % 4
        fig.text(0.055 + i * 0.235, 0.91, f"●  {label}   {sum(heard == code)}",
                 color=COLORS[code], weight="bold", size=12)

    times = fig.add_axes([0.158, 0.113, 0.78, 0.124])
    for y, bit, color in [(1, 1, TEAL), (0, 2, ORANGE)]:
        times.vlines(tx, y - 0.27, y + 0.27, color=np.where(heard & bit, color, "#d4dde2"), lw=1.2)
    times.set(xlim=(0, 48), ylim=(-0.55, 1.55), xlabel="Transmission time (s)")
    times.set_yticks([1, 0], ["Stop 186", "Stop 526"], weight="bold")
    times.spines[["left", "right", "top"]].set_visible(False)
    times.spines["bottom"].set_color("#a3b6c0")
    times.tick_params(length=0, pad=7, colors=INK)
    fig.text(0.055, 0.012, "Buildings  ·  Run 0      |      Map data © OpenStreetMap contributors  ·  "
             "www.openstreetmap.org/copyright", color="#455e70", size=9)
    fig.savefig("doc/media/delivery.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path("results"))
    plot(parser.parse_args().directory)
