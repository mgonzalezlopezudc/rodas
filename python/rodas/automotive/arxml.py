# SPDX-License-Identifier: LGPL-3.0-or-later
"""Import a deliberately restricted AUTOSAR R24-11 CAN system extract.

This is not an XSD validator. See examples/automotive/import/README.md for
supported constructs and required external schema validation.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from .dbc import Message, Signal
from .xml_source import parse as parse_xml

NS = 'http://autosar.org/schema/r4.0}'
XSI = 'http://www.w3.org/2001/XMLSchema-instance}'

# Fail closed: this small whitelist describes every supported element.
CHILDREN = {
    'AUTOSAR': {'AR-PACKAGES'}, 'AR-PACKAGES': {'AR-PACKAGE'},
    'AR-PACKAGE': {'SHORT-NAME', 'ELEMENTS', 'AR-PACKAGES'},
    'ELEMENTS': {'CAN-CLUSTER', 'ECU-INSTANCE', 'CAN-FRAME', 'I-SIGNAL-I-PDU', 'I-SIGNAL'},
    'CAN-CLUSTER': {'SHORT-NAME', 'CAN-CLUSTER-VARIANTS'},
    'CAN-CLUSTER-VARIANTS': {'CAN-CLUSTER-CONDITIONAL'},
    'CAN-CLUSTER-CONDITIONAL': {'PHYSICAL-CHANNELS', 'BAUDRATE'},
    'PHYSICAL-CHANNELS': {'CAN-PHYSICAL-CHANNEL'},
    'CAN-PHYSICAL-CHANNEL': {'SHORT-NAME', 'COMM-CONNECTORS', 'FRAME-TRIGGERINGS'},
    'COMM-CONNECTORS': {'COMMUNICATION-CONNECTOR-REF-CONDITIONAL'},
    'COMMUNICATION-CONNECTOR-REF-CONDITIONAL': {'COMMUNICATION-CONNECTOR-REF'},
    'FRAME-TRIGGERINGS': {'CAN-FRAME-TRIGGERING'},
    'CAN-FRAME-TRIGGERING': {'SHORT-NAME', 'FRAME-PORT-REFS', 'FRAME-REF',
                             'CAN-ADDRESSING-MODE', 'CAN-FRAME-TX-BEHAVIOR', 'IDENTIFIER'},
    'FRAME-PORT-REFS': {'FRAME-PORT-REF'},
    'ECU-INSTANCE': {'SHORT-NAME', 'CONNECTORS'},
    'CONNECTORS': {'CAN-COMMUNICATION-CONNECTOR'},
    'CAN-COMMUNICATION-CONNECTOR': {'SHORT-NAME', 'ECU-COMM-PORT-INSTANCES'},
    'ECU-COMM-PORT-INSTANCES': {'FRAME-PORT'},
    'FRAME-PORT': {'SHORT-NAME', 'COMMUNICATION-DIRECTION'},
    'CAN-FRAME': {'SHORT-NAME', 'FRAME-LENGTH', 'PDU-TO-FRAME-MAPPINGS'},
    'PDU-TO-FRAME-MAPPINGS': {'PDU-TO-FRAME-MAPPING'},
    'PDU-TO-FRAME-MAPPING': {'SHORT-NAME', 'PDU-REF', 'START-POSITION', 'PACKING-BYTE-ORDER'},
    'I-SIGNAL-I-PDU': {'SHORT-NAME', 'LENGTH', 'I-PDU-TIMING-SPECIFICATIONS', 'I-SIGNAL-TO-PDU-MAPPINGS'},
    'I-PDU-TIMING-SPECIFICATIONS': {'I-PDU-TIMING'},
    'I-PDU-TIMING': {'TRANSMISSION-MODE-DECLARATION'},
    'TRANSMISSION-MODE-DECLARATION': {'TRANSMISSION-MODE-TRUE-TIMING'},
    'TRANSMISSION-MODE-TRUE-TIMING': {'CYCLIC-TIMING'},
    'CYCLIC-TIMING': {'TIME-OFFSET', 'TIME-PERIOD'},
    'TIME-OFFSET': {'VALUE'}, 'TIME-PERIOD': {'VALUE'},
    'I-SIGNAL-TO-PDU-MAPPINGS': {'I-SIGNAL-TO-I-PDU-MAPPING'},
    'I-SIGNAL-TO-I-PDU-MAPPING': {'SHORT-NAME', 'I-SIGNAL-REF', 'PACKING-BYTE-ORDER', 'START-POSITION'},
    'I-SIGNAL': {'SHORT-NAME', 'LENGTH'},
}
LEAVES = {'SHORT-NAME', 'BAUDRATE', 'COMMUNICATION-CONNECTOR-REF', 'FRAME-PORT-REF', 'FRAME-REF',
          'CAN-ADDRESSING-MODE', 'CAN-FRAME-TX-BEHAVIOR', 'IDENTIFIER',
          'COMMUNICATION-DIRECTION', 'FRAME-LENGTH', 'PDU-REF', 'START-POSITION',
          'PACKING-BYTE-ORDER', 'LENGTH', 'VALUE', 'I-SIGNAL-REF'}
REFS = {'COMMUNICATION-CONNECTOR-REF': 'CAN-COMMUNICATION-CONNECTOR',
        'FRAME-PORT-REF': 'FRAME-PORT', 'FRAME-REF': 'CAN-FRAME',
        'PDU-REF': 'I-SIGNAL-I-PDU', 'I-SIGNAL-REF': 'I-SIGNAL'}


def _normalize(node):
    if not node.tag.startswith(NS):
        node.fail('expected AUTOSAR r4.0 namespace')
    node.tag = node.tag[len(NS):]
    attrs = {'UUID'}
    if node.tag == 'AUTOSAR':
        attrs.add(XSI + 'schemaLocation')
        schema = node.attrs.get(XSI + 'schemaLocation', '')
        if schema != 'http://autosar.org/schema/r4.0 AUTOSAR_00053.xsd':
            node.fail('expected R24-11 AUTOSAR_00053.xsd schema location')
    if node.tag in REFS:
        attrs.add('DEST')
        if node.attrs.get('DEST') != REFS[node.tag]:
            node.fail(f'expected DEST={REFS[node.tag]}')
    if node.tag not in CHILDREN and node.tag not in LEAVES:
        node.fail(f'unsupported element {node.tag}')
    for child in node.children:
        _normalize(child)
    node.only(CHILDREN.get(node.tag, set()), attrs, allow_text=node.tag in LEAVES)
    if node.tag in LEAVES:
        node.value()


def _number(node, integer=False):
    try:
        value = Decimal(node.value())
    except InvalidOperation:
        node.fail('invalid decimal number')
    if not value.is_finite() or (integer and value != value.to_integral_value()):
        node.fail('expected finite integral value' if integer else 'expected finite value')
    return int(value) if integer else value


def _path(node, *tags):
    for tag in tags:
        node = node.one(tag)
    return node


def _index(node, names, index):
    short = node.one('SHORT-NAME', required=False)
    if short:
        name = short.value()
        if '/' in name:
            short.fail('SHORT-NAME cannot contain /')
        names = names + (name,)
        qualified = '/' + '/'.join(names)
        if qualified in index:
            short.fail(f'duplicate qualified name {qualified}')
        index[qualified] = node
    for child in node.children:
        _index(child, names, index)


def _resolve(ref, index):
    path = ref.value()
    if not path.startswith('/') or path not in index:
        ref.fail(f'unknown qualified reference {path!r}')
    target = index[path]
    if target.tag != REFS[ref.tag]:
        ref.fail(f'{path} does not name {REFS[ref.tag]}')
    return target


def _ancestor(node, tag):
    while node and node.tag != tag:
        node = node.parent
    if not node:
        raise ValueError(f'no {tag} ancestor')
    return node


@dataclass(frozen=True)
class Frame:
    message: Message
    sender: str
    receivers: tuple
    offset: Decimal
    period: Decimal
    bitrate: int
    source: str
    locations: dict

    def parameters(self, values):
        return {**self.message.can_parameters(values), 'startTime': f'{self.offset}s',
                'sendInterval': f'{self.period}s'}


def load(path):
    """Return supported CAN frames, with locations, raw unsigned signals and timing."""
    root = parse_xml(path)
    _normalize(root)
    if root.tag != 'AUTOSAR':
        root.fail('expected AUTOSAR root')
    index = {}
    _index(root, (), index)
    clusters = [node for node in index.values() if node.tag == 'CAN-CLUSTER']
    if len(clusters) != 1:
        root.fail(f'expected one CAN cluster, found {len(clusters)}')
    variant = _path(clusters[0], 'CAN-CLUSTER-VARIANTS', 'CAN-CLUSTER-CONDITIONAL')
    bitrate = _number(variant.one('BAUDRATE'), True)
    if bitrate <= 0:
        variant.fail('bitrate must be positive in bit/s')
    channel = _path(variant, 'PHYSICAL-CHANNELS', 'CAN-PHYSICAL-CHANNEL')
    # A frame port can resolve to a valid ECU on an unconnected connector.
    # Older extracts omit wiring and provide only the logical port assignments.
    wiring = channel.one('COMM-CONNECTORS', required=False)
    connectors = {}
    if wiring is not None:
        for entry in wiring.children:
            ref = entry.one('COMMUNICATION-CONNECTOR-REF')
            connector = _resolve(ref, index)
            if ref.value() in connectors:
                ref.fail('duplicate physical channel connector')
            connectors[ref.value()] = connector
    triggers = _path(channel, 'FRAME-TRIGGERINGS').all('CAN-FRAME-TRIGGERING')
    if not triggers:
        channel.fail('expected at least one CAN frame triggering')
    result, identifiers = [], set()
    for trigger in triggers:
        mode = trigger.one('CAN-ADDRESSING-MODE').value()
        behavior = trigger.one('CAN-FRAME-TX-BEHAVIOR').value()
        identifier = _number(trigger.one('IDENTIFIER'), True)
        if mode != 'STANDARD' or behavior != 'CAN-20' or not 0 <= identifier <= 0x7ff:
            trigger.fail('only standard Classical CAN identifiers and CAN-20 are supported')
        if identifier in identifiers:
            trigger.fail(f'duplicate CAN identifier {identifier}')
        identifiers.add(identifier)
        ports = trigger.one('FRAME-PORT-REFS').all('FRAME-PORT-REF')
        senders, receivers, port_locations = [], [], {}
        for ref in ports:
            port = _resolve(ref, index)
            if wiring is not None:
                connector = _ancestor(port, 'CAN-COMMUNICATION-CONNECTOR')
                if not any(connector is target for target in connectors.values()):
                    ref.fail('frame port connector is not wired to the physical channel')
            ecu = _ancestor(port, 'ECU-INSTANCE').one('SHORT-NAME').value()
            direction = port.one('COMMUNICATION-DIRECTION').value()
            if direction not in ('IN', 'OUT'):
                port.fail('expected IN or OUT communication direction')
            (senders if direction == 'OUT' else receivers).append(ecu)
            port_locations[ecu] = f'{ref.source}:{ref.line}:{ref.column}'
        if len(senders) != 1 or not receivers or len(set(senders + receivers)) != len(senders + receivers):
            trigger.fail('expected one sender and distinct receivers')
        frame = _resolve(trigger.one('FRAME-REF'), index)
        size = _number(frame.one('FRAME-LENGTH'), True)
        if not 1 <= size <= 8:
            frame.fail('frame length must be 1..8 bytes')
        mapping = _path(frame, 'PDU-TO-FRAME-MAPPINGS', 'PDU-TO-FRAME-MAPPING')
        if _number(mapping.one('START-POSITION'), True) != 0:
            mapping.fail('only a PDU at bit offset zero is supported')
        if mapping.one('PACKING-BYTE-ORDER').value() != 'MOST-SIGNIFICANT-BYTE-LAST':
            mapping.fail('only little-endian PDU mapping is supported')
        pdu = _resolve(mapping.one('PDU-REF'), index)
        if _number(pdu.one('LENGTH'), True) != size:
            pdu.fail('PDU and frame lengths must match')
        timing = _path(pdu, 'I-PDU-TIMING-SPECIFICATIONS', 'I-PDU-TIMING',
                       'TRANSMISSION-MODE-DECLARATION', 'TRANSMISSION-MODE-TRUE-TIMING', 'CYCLIC-TIMING')
        offset_node = _path(timing, 'TIME-OFFSET', 'VALUE')
        period_node = _path(timing, 'TIME-PERIOD', 'VALUE')
        offset, period = _number(offset_node), _number(period_node)
        if offset < 0:
            offset_node.fail('offset must be nonnegative in seconds')
        if period <= 0:
            period_node.fail('period must be positive in seconds')
        mappings = pdu.one('I-SIGNAL-TO-PDU-MAPPINGS').all('I-SIGNAL-TO-I-PDU-MAPPING')
        if not mappings:
            pdu.fail('expected at least one signal mapping')
        signals, used, signal_locations = [], set(), {}
        for entry in mappings:
            if entry.one('PACKING-BYTE-ORDER').value() != 'MOST-SIGNIFICANT-BYTE-LAST':
                entry.fail('only little-endian signals are supported')
            start = _number(entry.one('START-POSITION'), True)
            signal = _resolve(entry.one('I-SIGNAL-REF'), index)
            length = _number(signal.one('LENGTH'), True)
            name = signal.one('SHORT-NAME').value()
            if start < 0 or not 1 <= length <= 64 or start + length > size * 8:
                entry.fail('signal exceeds the frame')
            bits = set(range(start, start + length))
            if bits & used or any(s.name == name for s in signals):
                entry.fail('overlapping or duplicate signal')
            used |= bits
            signal_locations[name] = f'{entry.source}:{entry.line}:{entry.column}'
            signals.append(Signal(name, start, length, True, False, Fraction(1), Fraction(0)))
        message = Message(identifier, frame.one('SHORT-NAME').value(), size, signals)
        result.append(Frame(message, senders[0], tuple(receivers), offset, period, bitrate,
                            f'{trigger.source}:{trigger.line}:{trigger.column}',
                            {'ports': port_locations, 'signals': signal_locations,
                             'frame': f'{frame.source}:{frame.line}:{frame.column}',
                             'pdu': f'{pdu.source}:{pdu.line}:{pdu.column}'}))
    return result


def main():
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', help='AUTOSAR R24-11 XML file')
    parser.add_argument('--values', required=True,
                        help='JSON object mapping frame names to raw signal values')
    args = parser.parse_args()
    frames = load(args.input)
    values = json.loads(args.values)
    if set(values) != {frame.message.name for frame in frames}:
        parser.error('values must contain exactly the imported frame names')
    # Construct the whole result before writing, so unsupported input cannot
    # leave a partially generated configuration on stdout.
    output = [{'frame': frame.message.name, 'sender': frame.sender,
               'receivers': frame.receivers, 'bitrate_bps': frame.bitrate,
               'source': frame.source, 'locations': frame.locations,
               'parameters': frame.parameters(values[frame.message.name])}
              for frame in frames]
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
