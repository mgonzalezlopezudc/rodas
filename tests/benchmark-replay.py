"""Measure connected replay parsing on a deterministic synthetic Cmdenv log."""

import hashlib
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "showcases/wireless/itsg5/replay"))
from connected import parse


def recording(count):
    yield "Preparing for running configuration Domain, run #0..."
    for car in ("front", "middle", "rear"):
        yield f"0|VehiclePlatform.sumoManager|SUMO sample {car} 20 10 90 15 0"
    for i in range(count):
        ms = 100 * i
        stamp = f"{ms / 1000}|VehiclePlatform"
        identity = f"serial={i % 256} generationMs={ms}"
        yield f"{stamp}.source|BrakeCommand action=10/0 {identity} expiresMs={ms + 1000} cancel=0 deceleration=4.5"
        yield f"{stamp}.rear.mobility|SUMO requested speed rear 14.55 owner=VehiclePlatform.sink"
        yield f"{stamp}.sink|BrakeActuation {identity} disposition=apply path=FlexRay channel=A slot=3"
        step = f"{(ms + 100) / 1000}|VehiclePlatform.sumoManager"
        yield f"{step}|SUMO set speed rear 14.55"
        yield f"{step}|SUMO sample rear {20 + i} 10 90 14.55 0"
    yield "<!> Simulation time limit reached"


def main():
    count = 4000
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "platform.log"
        path.write_text("\n".join(recording(count)) + "\n")
        start = time.perf_counter()
        cpu = time.process_time()
        result = parse(path)
        metrics = dict(cpu_seconds=time.process_time() - cpu, elapsed_seconds=time.perf_counter() - start,
                       peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        warnings = result["warnings"]
        if len(warnings) != count or any(w.get("submitted") != (i + 1) * 100 for i, w in enumerate(warnings)):
            raise ValueError("Unexpected speed submission history")
        encoded = json.dumps(result, sort_keys=True, allow_nan=False).encode()
        print(json.dumps(dict(metrics, commands=count, input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                              output_sha256=hashlib.sha256(encoded).hexdigest()), indent=2))


if __name__ == "__main__":
    main()
