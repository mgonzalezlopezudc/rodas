# SPDX-License-Identifier: LGPL-3.0-or-later
"""Small XML tree with source coordinates for restricted scenario importers."""
from dataclasses import dataclass, field
from pathlib import Path
from xml.parsers import expat


@dataclass
class Node:
    tag: str
    attrs: dict
    line: int
    column: int
    source: str
    children: list = field(default_factory=list)
    text: str = ''
    parent: object = None

    def fail(self, message):
        raise ValueError(f'{self.source}:{self.line}:{self.column}: {message}')

    def only(self, tags, attributes=(), allow_text=False):
        for child in self.children:
            if child.tag not in tags:
                child.fail(f'unsupported {child.tag} under {self.tag}')
        for name in self.attrs:
            if name not in attributes:
                self.fail(f'unsupported attribute {name} on {self.tag}')
        if not allow_text and self.text.strip():
            self.fail(f'unexpected text in {self.tag}')
        return self

    def all(self, tag):
        return [child for child in self.children if child.tag == tag]

    def one(self, tag, required=True):
        found = self.all(tag)
        if len(found) > 1 or (required and not found):
            self.fail(f'expected {"exactly one" if required else "at most one"} {tag}, found {len(found)}')
        return found[0] if found else None

    def value(self):
        if self.children or not self.text.strip():
            self.fail(f'{self.tag} must contain a value')
        return self.text.strip()


def parse(path):
    """Parse an XML file without external entities, retaining line and column."""
    path = Path(path)
    parser = expat.ParserCreate(namespace_separator='}')
    stack = []
    root = None

    def start(tag, attrs):
        nonlocal root
        node = Node(tag, attrs, parser.CurrentLineNumber, parser.CurrentColumnNumber + 1, str(path))
        if stack:
            node.parent = stack[-1]
            stack[-1].children.append(node)
        else:
            root = node
        stack.append(node)

    def end(tag):
        stack.pop()

    def data(text):
        if stack:
            stack[-1].text += text

    def forbidden(*args):
        raise ValueError(f'{path}:{parser.CurrentLineNumber}:{parser.CurrentColumnNumber + 1}: DTD and entities are unsupported')

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = data
    parser.StartDoctypeDeclHandler = forbidden
    parser.ExternalEntityRefHandler = forbidden
    try:
        parser.Parse(path.read_bytes(), True)
    except expat.ExpatError as exc:
        raise ValueError(f'{path}:{exc.lineno}:{exc.offset + 1}: {exc}') from exc
    if root is None:
        raise ValueError(f'{path}: empty document')
    return root
