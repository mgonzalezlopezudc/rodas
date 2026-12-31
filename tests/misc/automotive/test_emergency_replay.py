# SPDX-License-Identifier: LGPL-3.0-or-later
"""Drive the emergency replay's time and case controls over synthetic records."""

from pathlib import Path
import shutil
import subprocess
import unittest


SHOWCASE = Path(__file__).resolve().parents[3] / "showcases/automotive/emergency"


@unittest.skipUnless(shutil.which("node"), "The emergency replay needs Node.js for headless checks")
class EmergencyReplayTest(unittest.TestCase):
    def test_seek_and_switch_cases(self):
        # Supply only the controls used for playback. Drawing is outside this check.
        subprocess.run(["node", "-"], cwd=SHOWCASE, check=True, text=True, input=r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

function element() {
    return {
        options: [], children: [], style: {}, classList: {toggle() {}},
        add(option) { this.options.push(option); },
        append(child) { this.children.push(child); },
        replaceChildren() { this.children = []; },
        setAttribute() {}, querySelector: element, insertRow: element, insertCell: element,
        getContext: () => new Proxy({}, {get: () => () => {}})
    };
}
const controls = new Map();
function control(id) {
    if (!controls.has(id)) controls.set(id, element());
    return controls.get(id);
}

const common = {
    events: [[0,"sense"]], clearance: 1,
    samples: [[0,0,0,5,0,0], [1,5,0,8,0,0], [1,6,0,10,0,0], [2,16,0,12,0,0]]
};
const cases = [
    {...common, name:"Cooperative", visibility:[[1,false],[1,true]], queue:[[0,2],[1,1],[1,0]],
        reports:[[0,0,2,1],[0,0,1,2],[0,0,null,3],[0,0,1,4]]},
    {...common, name:"Reference"}
];
vm.runInNewContext(fs.readFileSync("replay.js", "utf8"), {
    window: {EMERGENCY: {scene: {crossingX: 0}, cases}, addEventListener() {}},
    document: {getElementById: control, querySelector: element, createElement: element},
    devicePixelRatio: 1, Option: class {}, cancelAnimationFrame() {}, drawStreet() {}
});

function seek(time) {
    control("time").oninput({target: {valueAsNumber: time}});
    return ["speed","local","depth","reports"].map(id => String(control(id).textContent));
}
assert.deepEqual(seek(2), ["43.2","Visible","0 packets","3"]);
assert.deepEqual(seek(0.999), ["18.0","—","2 packets","0"]);
assert.deepEqual(seek(1), ["36.0","Visible","0 packets","2"]);
control("run").selectedIndex = 1;
control("run").onchange();
assert.deepEqual(seek(1), ["36.0","—","—","—"]);
control("run").selectedIndex = 0;
control("run").onchange();
assert.deepEqual(seek(1), ["36.0","Visible","0 packets","2"]);
""")
