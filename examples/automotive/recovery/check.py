# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check a LIN-triggered CAN service and independent UDP cluster."""
from pathlib import Path
import sys
import tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require

with tempfile.TemporaryDirectory(prefix="rodas-recovery-") as temp:
    for config in ("Door", "NoDoor"):
        run = Run(Path(temp), AUTO / "recovery", config)
        state = run.samples["gateway.app[0]", "udpState"]
        remote = run.samples["peer.app[0]", "udpState"]
        reply = run.samples["gateway.app[0]", "udpResponseDelay"]
        unlock = run.samples["body.app[0]", "unlockDelay"]
        if config == "Door":
            require(state == [(0.020583333333, 1), (0.050583333333, 0)], state)
            require(remote == [(0.020589143333, 1), (0.060589143333, 0)], remote)
            require(reply == [(0.020601673333, 0.00001834)], reply)
            require(unlock == [(0.024075333333, 0.003492)], unlock)
            require(run.values("gateway.app[0]", "udpSent") == [1, 2, 1, 1, 1, 1, 1], config)
            require(run.values("peer.app[0]", "udpSent") == [3], config)
        else:
            require(not (state or remote or reply or unlock), config)
        print(config, "UDP states", state, remote, "reply", reply, "CAN", unlock)
