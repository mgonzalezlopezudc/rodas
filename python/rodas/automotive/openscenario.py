# SPDX-License-Identifier: LGPL-3.0-or-later
"""Translate a small, fail-closed OpenSCENARIO XML 1.2 subset to SUMO inputs.

This is not an XSD validator. The network and each actor's route are supplied
by the caller because an empty RoadNetwork has no road geometry of its own.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from .xml_source import parse as parse_xml


def require(node, children=(), attrs=()):
    node.only(set(children), set(attrs))
    return node


def path(node, *tags):
    for tag in tags:
        node = node.one(tag)
    return node


def attribute(node, name):
    value = node.attrs.get(name)
    if value is None or value == '':
        node.fail(f'missing {name}')
    return value


def number(node, name):
    raw = attribute(node, name)
    try:
        value = float(raw)
    except ValueError:
        node.fail(f'invalid numeric {name}={raw!r}')
    if not math.isfinite(value):
        node.fail(f'non-finite {name}')
    return value


def timed_trigger(node):
    require(node, ['ConditionGroup'])
    group = require(node.one('ConditionGroup'), ['Condition'])
    condition = require(group.one('Condition'), ['ByValueCondition'], ['name', 'delay', 'conditionEdge'])
    if number(condition, 'delay') != 0 or attribute(condition, 'conditionEdge') != 'none':
        condition.fail('only zero-delay level conditions are supported')
    byvalue = require(condition.one('ByValueCondition'), ['SimulationTimeCondition'])
    time = require(byvalue.one('SimulationTimeCondition'), attrs=['value', 'rule'])
    if attribute(time, 'rule') != 'greaterOrEqual':
        time.fail('only simulation time greaterOrEqual is supported')
    result = number(time, 'value')
    if result < 0:
        time.fail('simulation time cannot be negative')
    return result



def event_trigger(node, actor, actors):
    require(node, ['ConditionGroup'])
    group = require(node.one('ConditionGroup'), ['Condition'])
    condition = require(group.one('Condition'), ['ByValueCondition', 'ByEntityCondition'],
                        ['name', 'delay', 'conditionEdge'])
    if number(condition, 'delay') != 0 or attribute(condition, 'conditionEdge') != 'none':
        condition.fail('only zero-delay level conditions are supported')
    if condition.all('ByValueCondition'):
        if condition.all('ByEntityCondition'):
            condition.fail('exactly one condition is supported')
        return {'type': 'time', 'value': timed_trigger(node)}
    byentity = require(condition.one('ByEntityCondition'), ['TriggeringEntities', 'EntityCondition'])
    triggering = require(byentity.one('TriggeringEntities'), ['EntityRef'], ['triggeringEntitiesRule'])
    if attribute(triggering, 'triggeringEntitiesRule') != 'any':
        triggering.fail('only a single triggering entity with rule any is supported')
    ref = require(triggering.one('EntityRef'), attrs=['entityRef'])
    if attribute(ref, 'entityRef') != actor:
        ref.fail('triggering entity must be the action actor')
    entity_condition = require(byentity.one('EntityCondition'), ['RelativeDistanceCondition'])
    distance = require(entity_condition.one('RelativeDistanceCondition'),
                       attrs=['entityRef', 'freespace', 'relativeDistanceType',
                              'coordinateSystem', 'rule', 'value'])
    other = attribute(distance, 'entityRef')
    if other not in actors or other == actor:
        distance.fail(f'unknown or identical distance reference actor {other!r}')
    if (attribute(distance, 'freespace') != 'false' or
            attribute(distance, 'relativeDistanceType') != 'euclidianDistance' or
            attribute(distance, 'coordinateSystem') != 'entity' or attribute(distance, 'rule') != 'lessThan'):
        distance.fail('only reference-point Euclidean distance lessThan is supported')
    value = number(distance, 'value')
    if value <= 0:
        distance.fail('distance threshold must be positive in metres')
    return {'type': 'distance', 'other': other, 'value': value}


def speed_action(node):
    require(node, ['LongitudinalAction'])
    longitudinal = require(node.one('LongitudinalAction'), ['SpeedAction'])
    action = require(longitudinal.one('SpeedAction'), ['SpeedActionDynamics', 'SpeedActionTarget'])
    dynamics = require(action.one('SpeedActionDynamics'), attrs=['dynamicsShape', 'dynamicsDimension', 'value'])
    if (attribute(dynamics, 'dynamicsShape') != 'step' or
            attribute(dynamics, 'dynamicsDimension') != 'time' or number(dynamics, 'value') != 0):
        dynamics.fail('only instantaneous step speed actions are supported')
    target = require(action.one('SpeedActionTarget'), ['AbsoluteTargetSpeed'])
    speed = require(target.one('AbsoluteTargetSpeed'), attrs=['value'])
    value = number(speed, 'value')
    if value < 0:
        speed.fail('speed must be nonnegative in m/s')
    return value



def lane_action(node, actor):
    require(node, ['LateralAction'])
    lateral = require(node.one('LateralAction'), ['LaneChangeAction'])
    action = require(lateral.one('LaneChangeAction'), ['LaneChangeActionDynamics', 'LaneChangeTarget'], ['targetLaneOffset'])
    if 'targetLaneOffset' in action.attrs and number(action, 'targetLaneOffset') != 0:
        action.fail('only zero lane offset is supported')
    dynamics = require(action.one('LaneChangeActionDynamics'), attrs=['dynamicsShape', 'dynamicsDimension', 'value'])
    if (attribute(dynamics, 'dynamicsShape') != 'step' or
            attribute(dynamics, 'dynamicsDimension') != 'time' or number(dynamics, 'value') != 0):
        dynamics.fail('only instantaneous step lane changes are supported')
    target = require(action.one('LaneChangeTarget'), ['RelativeTargetLane'])
    relative = require(target.one('RelativeTargetLane'), attrs=['entityRef', 'value'])
    delta = number(relative, 'value')
    if attribute(relative, 'entityRef') != actor or delta not in (-1, 1):
        relative.fail('only one adjacent lane relative to the action actor is supported')
    return int(delta)



def trajectory_action(node):
    require(node, ['RoutingAction'])
    routing = require(node.one('RoutingAction'), ['FollowTrajectoryAction'])
    follow = require(routing.one('FollowTrajectoryAction'), ['TrajectoryRef', 'TimeReference', 'TrajectoryFollowingMode'])
    mode = require(follow.one('TrajectoryFollowingMode'), attrs=['followingMode'])
    if attribute(mode, 'followingMode') != 'position':
        mode.fail('only position trajectory following is supported')
    time_ref = require(follow.one('TimeReference'), ['Timing'])
    timing = require(time_ref.one('Timing'), attrs=['domainAbsoluteRelative', 'offset', 'scale'])
    if attribute(timing, 'domainAbsoluteRelative') != 'relative' or number(timing, 'offset') != 0 or number(timing, 'scale') != 1:
        timing.fail('only unscaled relative trajectory timing is supported')
    ref = require(follow.one('TrajectoryRef'), ['Trajectory'])
    trajectory = require(ref.one('Trajectory'), ['Shape'], ['name', 'closed'])
    if attribute(trajectory, 'closed') != 'false':
        trajectory.fail('closed trajectories are unsupported')
    shape = require(trajectory.one('Shape'), ['Polyline'])
    polyline = require(shape.one('Polyline'), ['Vertex'])
    vertices = polyline.all('Vertex')
    if len(vertices) != 2:
        polyline.fail('only two-vertex straight trajectories are supported')
    result = []
    for vertex in vertices:
        require(vertex, ['Position'], ['time'])
        pos = require(vertex.one('Position'), ['WorldPosition'])
        world = require(pos.one('WorldPosition'), attrs=['x', 'y', 'h'])
        if abs(number(world, 'h')) > 1e-9:
            world.fail('only east-facing trajectory positions are supported')
        result.append([number(vertex, 'time'), number(world, 'x'), number(world, 'y')])
    first, last = result
    if (first[0] != 0 or last[0] <= 0 or abs(first[2] - last[2]) > 1e-9 or
            first[1] >= last[1] or not math.isclose(last[0] * 10, round(last[0] * 10), abs_tol=1e-8)):
        polyline.fail('trajectory must be eastbound, straight and end on the 0.1 s grid')
    return result


def event_action(node, actor):
    if node.all('LongitudinalAction'):
        return {'type': 'speed', 'value': speed_action(node)}
    if node.all('LateralAction'):
        return {'type': 'lane', 'value': lane_action(node, actor)}
    return {'type': 'trajectory', 'value': trajectory_action(node)}


def lane_at(net, edge_id, position, front_offset):
    """Project a world position to a lane centerline on the bound first edge."""
    edge = next((item for item in net.iterfind('edge') if item.get('id') == edge_id), None)
    if edge is None:
        position.fail(f'unknown SUMO edge {edge_id}')
    return _project_to_lane(edge, position, front_offset)


def _project_to_lane(edge, position, front_offset):
    x, y = number(position, 'x') + front_offset, number(position, 'y')
    h = number(position, 'h')
    if abs(h) > 1e-9:
        position.fail('only east-facing world headings are supported')
    matches = []
    for lane in edge.findall('lane'):
        points = [tuple(map(float, pair.split(','))) for pair in lane.get('shape', '').split()]
        if len(points) != 2 or abs(points[0][1] - points[1][1]) > 1e-9 or points[1][0] <= points[0][0]:
            position.fail('bound edge must have straight eastbound lanes')
        x0, y0 = points[0][:2]
        x1 = points[1][0]
        if x0 <= x <= x1 and abs(y - y0) <= 0.01:
            matches.append((int(lane.get('index')), (x - x0) * float(lane.get('length')) / (x1 - x0)))
    if len(matches) != 1:
        position.fail('world position must match one lane center within 0.01 m')
    return matches[0]


def vehicle(node):
    require(node, ['BoundingBox', 'Performance', 'Axles', 'Properties'], ['name', 'vehicleCategory'])
    if attribute(node, 'vehicleCategory') != 'car':
        node.fail('only cars are supported')
    box = require(node.one('BoundingBox'), ['Center', 'Dimensions'])
    center = require(box.one('Center'), attrs=['x', 'y', 'z'])
    # SUMO and OpenSCENARIO origins differ; equal vehicle lengths in the
    # example make front-to-front and center-to-center spacing equivalent.
    center_x = number(center, 'x')
    center_y, center_z = number(center, 'y'), number(center, 'z')
    dim = require(box.one('Dimensions'), attrs=['width', 'length', 'height'])
    dimensions = {name: number(dim, name) for name in ('length', 'width', 'height')}
    # SUMO uses a 2D front-bumper point. Do not silently drop a lateral
    # offset or a box whose bottom is not at the world-position ground plane.
    if abs(center_y) > 1e-9 or abs(center_z - dimensions['height'] / 2) > 1e-9:
        center.fail('expected zero lateral center and vertical center at half the height')
    perf = require(node.one('Performance'), attrs=['maxSpeed', 'maxAcceleration', 'maxDeceleration'])
    performance = {name: number(perf, name) for name in ('maxSpeed', 'maxAcceleration', 'maxDeceleration')}
    if any(v <= 0 for v in [*dimensions.values(), *performance.values()]):
        node.fail('dimensions and performance must be positive SI values')
    axles = require(node.one('Axles'), ['FrontAxle', 'RearAxle'])
    for name in ('FrontAxle', 'RearAxle'):
        axle = require(axles.one(name), attrs=['maxSteering', 'wheelDiameter', 'trackWidth', 'positionX', 'positionZ'])
        for key in ('maxSteering', 'wheelDiameter', 'trackWidth', 'positionX', 'positionZ'):
            number(axle, key)
    require(node.one('Properties'))
    return {**dimensions, **performance, 'centerX': center_x,
            'frontOffset': center_x + dimensions['length'] / 2}


def load(pathname, network, routes):
    """Return a validated intermediate scenario. Routes map actor to SUMO edge IDs."""
    root = parse_xml(pathname)
    if root.tag != 'OpenSCENARIO':
        root.fail('expected OpenSCENARIO root')
    require(root, ['FileHeader', 'CatalogLocations', 'RoadNetwork', 'Entities', 'Storyboard'])
    header = require(root.one('FileHeader'), attrs=['revMajor', 'revMinor', 'date', 'description', 'author'])
    if (attribute(header, 'revMajor'), attribute(header, 'revMinor')) != ('1', '2'):
        header.fail('expected OpenSCENARIO XML 1.2')
    for attr in ('date', 'description', 'author'):
        attribute(header, attr)
    require(root.one('CatalogLocations'))
    require(root.one('RoadNetwork'))
    entities = require(root.one('Entities'), ['ScenarioObject'])
    actors = {}
    for entity in entities.all('ScenarioObject'):
        require(entity, ['Vehicle'], ['name'])
        name = attribute(entity, 'name')
        if name in actors:
            entity.fail(f'duplicate actor {name}')
        actors[name] = vehicle(entity.one('Vehicle'))
    if not actors or set(routes) != set(actors) or any(not route for route in routes.values()):
        entities.fail('provide one nonempty SUMO route per actor')
    net = ET.parse(network).getroot()
    edges = {}
    for edge in net.iterfind('edge'):
        # Lane projection uses the first matching edge in document order.
        edges.setdefault(edge.get('id'), edge)
    connections = {(item.get('from'), item.get('to')) for item in net.findall('connection')}
    for actor, route in routes.items():
        if any(edge not in edges for edge in route) or any(pair not in connections for pair in zip(route, route[1:])):
            entities.fail(f'invalid or disconnected SUMO route for {actor}')
    story = require(root.one('Storyboard'), ['Init', 'Story', 'StopTrigger'])
    init = require(story.one('Init'), ['Actions'])
    actions = require(init.one('Actions'), ['Private'])
    initialized = set()
    for private in actions.all('Private'):
        require(private, ['PrivateAction'], ['entityRef'])
        actor = attribute(private, 'entityRef')
        if actor not in actors or actor in initialized:
            private.fail(f'unknown or duplicate initialization actor {actor!r}')
        initialized.add(actor)
        position, speed = None, None
        for action in private.all('PrivateAction'):
            if action.all('TeleportAction'):
                require(action, ['TeleportAction'])
                teleport = require(action.one('TeleportAction'), ['Position'])
                pos = require(teleport.one('Position'), ['WorldPosition'])
                world = require(pos.one('WorldPosition'), attrs=['x', 'y', 'h'])
                if position is not None:
                    action.fail('duplicate position')
                edge = edges[routes[actor][0]]
                front_offset = actors[actor]['centerX'] + actors[actor]['length'] / 2
                position = _project_to_lane(edge, world, front_offset)
            else:
                if speed is not None:
                    action.fail('duplicate initial speed')
                speed = speed_action(action)
        if position is None or speed is None:
            private.fail('each actor needs one position and speed')
        actors[actor].update({'lane': position[0], 'position': position[1], 'speed': speed,
                              'route': routes[actor]})
    if initialized != set(actors):
        actions.fail(f'missing initializations for {sorted(set(actors) - initialized)}')
    story_element = require(story.one('Story'), ['Act'], ['name'])
    attribute(story_element, 'name')
    act = require(story_element.one('Act'), ['ManeuverGroup', 'StartTrigger'], ['name'])
    attribute(act, 'name')
    if timed_trigger(act.one('StartTrigger')) != 0:
        act.fail('only acts starting at time zero are supported')
    events, event_names = [], set()
    for group in act.all('ManeuverGroup'):
        require(group, ['Actors', 'Maneuver'], ['name', 'maximumExecutionCount'])
        if attribute(group, 'maximumExecutionCount') != '1':
            group.fail('only one maneuver-group execution is supported')
        actor_set = require(group.one('Actors'), ['EntityRef'], ['selectTriggeringEntities'])
        if attribute(actor_set, 'selectTriggeringEntities') != 'false':
            actor_set.fail('trigger-selected actors are unsupported')
        ref = require(actor_set.one('EntityRef'), attrs=['entityRef'])
        actor = attribute(ref, 'entityRef')
        if actor not in actors:
            ref.fail(f'unknown actor {actor!r}')
        maneuver = require(group.one('Maneuver'), ['Event'], ['name'])
        attribute(maneuver, 'name')
        for event in maneuver.all('Event'):
            require(event, ['Action', 'StartTrigger'], ['name', 'priority', 'maximumExecutionCount'])
            name = attribute(event, 'name')
            if name in event_names or attribute(event, 'priority') != 'overwrite' or attribute(event, 'maximumExecutionCount') != '1':
                event.fail('events need unique names, overwrite priority and one execution')
            event_names.add(name)
            action = require(event.one('Action'), ['PrivateAction'], ['name'])
            attribute(action, 'name')
            events.append({'name': name, 'actor': actor,
                           'trigger': event_trigger(event.one('StartTrigger'), actor, actors),
                           'action': event_action(action.one('PrivateAction'), actor),
                           'source': f'{event.source}:{event.line}:{event.column}'})
    if not events:
        act.fail('expected at least one event')
    stop = timed_trigger(story.one('StopTrigger'))
    timed = [event for event in events if event['trigger']['type'] == 'time']
    if stop <= 0 or any(not 0.1 <= event['trigger']['value'] < stop for event in timed):
        story.fail('timed events must be at least one step after start and before stop')
    if any(not math.isclose(value * 10, round(value * 10), abs_tol=1e-8)
           for value in [stop, *(event['trigger']['value'] for event in timed)]):
        story.fail('event and stop times must lie on the 0.1 s SUMO step grid')
    action_counts = Counter(event['actor'] for event in events)
    for event in events:
        if event['action']['type'] == 'trajectory':
            if event['trigger']['type'] != 'time' or event['trigger']['value'] + event['action']['value'][-1][0] > stop:
                story.fail('trajectory must use a timed trigger and finish by stop')
            if action_counts[event['actor']] != 1:
                story.fail('trajectory actor cannot have another scripted action')
    keys = [(event['trigger']['value'], event['actor']) for event in timed]
    if len(keys) != len(set(keys)):
        story.fail('simultaneous actions for one actor are unsupported')
    return {'version': '1.2', 'network': str(Path(network).resolve()), 'actors': actors,
            'events': events, 'stop': stop}


def write_inputs(scenario, output):
    """Write SUMO route XML and scheduled actions after parsing succeeds."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    root = ET.Element('routes')
    for name, actor in sorted(scenario['actors'].items()):
        ET.SubElement(root, 'vType', id=name, length=str(actor['length']), width=str(actor['width']),
                      maxSpeed=str(actor['maxSpeed']), accel=str(actor['maxAcceleration']),
                      decel=str(actor['maxDeceleration']), sigma='0', speedFactor='1')
        ET.SubElement(root, 'route', id=name, edges=' '.join(actor['route']))
        ET.SubElement(root, 'vehicle', id=name, type=name, route=name, depart='0',
                      departLane=str(actor['lane']), departPos=str(actor['position']),
                      departSpeed=str(actor['speed']))
    ET.ElementTree(root).write(output / 'routes.xml', encoding='unicode', xml_declaration=True)
    (output / 'actions.json').write_text(json.dumps(scenario, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input')
    parser.add_argument('--network', required=True)
    parser.add_argument('--route', action='append', nargs=2, metavar=('ACTOR', 'EDGES'), required=True,
                        help='map actor to comma-separated SUMO edges')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    routes = dict((actor, edges.split(',')) for actor, edges in args.route)
    if len(routes) != len(args.route):
        parser.error('duplicate actor route')
    write_inputs(load(args.input, args.network, routes), args.output)


if __name__ == '__main__':
    main()
