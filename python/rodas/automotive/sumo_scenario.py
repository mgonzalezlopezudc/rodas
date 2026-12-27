# SPDX-License-Identifier: LGPL-3.0-or-later
"""Execute a translated, single-owner OpenSCENARIO speed schedule in SUMO."""
import argparse
import json
import math
import os
from pathlib import Path
import sys


def run(scenario, route_file):
    """Return trigger log and trajectories sampled every 0.1 s.

    This driver owns both cars' longitudinal speed for the entire run. It
    disables SUMO's safety and acceleration constraints for this isolated
    scripted comparison; it must not be used with a live driving controller.
    """
    sumo_home = Path(os.environ.get('SUMO_HOME', '/usr/share/sumo'))
    sys.path.insert(0, str(sumo_home / 'tools'))
    try:
        import traci
    except ImportError as exc:
        raise RuntimeError(f'TraCI unavailable under {sumo_home}/tools; set SUMO_HOME') from exc
    command = [os.environ.get('SUMO_BINARY', 'sumo'), '-n', scenario['network'],
               '-r', str(route_file), '--step-length', '0.1', '--no-step-log', 'true',
               '--no-warnings', 'true']
    traci.start(command)
    conn = traci.getConnection()
    events, samples, initialized, pending = [], [], set(), list(scenario['events'])
    trajectories = {}
    try:
        while conn.simulation.getTime() < scenario['stop'] - 1e-8:
            time = conn.simulation.getTime()
            triggered = []
            for event in pending:
                trigger = event['trigger']
                if trigger['type'] == 'time':
                    ready = time + 1e-8 >= trigger['value']
                elif trigger['type'] == 'distance':
                    if event['actor'] not in initialized or trigger['other'] not in initialized:
                        continue
                    def reference(actor):
                        x, y = conn.vehicle.getPosition(actor)
                        heading = math.radians(conn.vehicle.getAngle(actor))
                        offset = scenario['actors'][actor]['frontOffset']
                        return x - offset * math.sin(heading), y - offset * math.cos(heading)
                    x1, y1 = reference(event['actor'])
                    x2, y2 = reference(trigger['other'])
                    # Treat values within 1 nm of the threshold as equal so
                    # roundoff cannot change a strict less-than trigger.
                    ready = math.hypot(x2 - x1, y2 - y1) < trigger['value'] - 1e-9
                else:
                    raise RuntimeError(f'unsupported trigger type: {trigger["type"]}')
                if ready:
                    if event['actor'] not in initialized:
                        raise RuntimeError(f'actor absent when event triggers: {event["actor"]}')
                    if any(item['actor'] == event['actor'] for item in triggered):
                        raise RuntimeError('simultaneous events for one actor are unsupported')
                    triggered.append(event)
            for event in triggered:
                action = event['action']
                if action['type'] == 'speed':
                    conn.vehicle.setSpeed(event['actor'], action['value'])
                elif action['type'] == 'lane':
                    lane = conn.vehicle.getLaneIndex(event['actor']) + action['value']
                    if lane < 0 or lane >= conn.edge.getLaneNumber(conn.vehicle.getRoadID(event['actor'])):
                        raise RuntimeError(f'no adjacent target lane for {event["actor"]}')
                    conn.vehicle.changeLane(event['actor'], lane, 0.1)
                elif action['type'] == 'trajectory':
                    first, last = action['value']
                    x, y = conn.vehicle.getPosition(event['actor'])
                    reference_x = x - scenario['actors'][event['actor']]['frontOffset']
                    if abs(reference_x - first[1]) > 0.01 or abs(y - first[2]) > 0.01:
                        raise RuntimeError('trajectory start does not match actor position within 0.01 m')
                    trajectories[event['actor']] = (time, first, last)
                    conn.vehicle.setSpeed(event['actor'], (last[1] - first[1]) / (last[0] - first[0]))
                else:
                    raise RuntimeError(f'unsupported action type {action["type"]}')
                events.append((event['name'], round(time, 6), event['actor']))
                pending.remove(event)
            for actor, (start, first, last) in list(trajectories.items()):
                next_time = time + 0.1
                fraction = min(1.0, max(0.0, (next_time - start) / last[0]))
                x = first[1] + fraction * (last[1] - first[1])
                y = first[2] + fraction * (last[2] - first[2])
                conn.vehicle.moveToXY(actor, '', 0, x + scenario['actors'][actor]['frontOffset'], y,
                                      angle=90, keepRoute=1, matchThreshold=1.0)
                if fraction == 1.0:
                    del trajectories[actor]
            conn.simulationStep()
            time = conn.simulation.getTime()
            present = set(conn.vehicle.getIDList())
            for actor in sorted(scenario['actors']):
                if actor not in present:
                    raise RuntimeError(f'actor absent at {time}: {actor}')
                if actor not in initialized:
                    conn.vehicle.setSpeedMode(actor, 0)
                    conn.vehicle.setLaneChangeMode(actor, 0)
                    conn.vehicle.setSpeed(actor, scenario['actors'][actor]['speed'])
                    initialized.add(actor)
                x, y = conn.vehicle.getPosition(actor)
                samples.append((round(time, 6), actor, x, y, conn.vehicle.getSpeed(actor)))
        if pending:
            raise RuntimeError(f'not all scheduled actions ran: {[event["name"] for event in pending]}')
    finally:
        conn.close()
    return events, samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('actions', help='generated actions.json')
    parser.add_argument('routes', help='generated routes.xml')
    args = parser.parse_args()
    scenario = json.loads(Path(args.actions).read_text())
    events, samples = run(scenario, args.routes)
    print(json.dumps({'events': events, 'samples': samples}, indent=2))


if __name__ == '__main__':
    main()
