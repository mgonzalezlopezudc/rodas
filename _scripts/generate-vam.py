# SPDX-License-Identifier: LGPL-3.0-or-later
"""Generate the VAM data types and field order using asn1tools and the ETSI v2.4.1 checkout."""

import hashlib
from pathlib import Path
import re
import sys

import asn1tools


def module(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected ASN.1 revision in {path}")
    return re.sub(r"/\*.*?\*/", "", data.decode(), flags=re.S).replace("WITH SUCCESSORS", "")


def generate(types):
    generated = {}
    blocks = []

    def data_type(name):
        if name in generated:
            return generated[name]
        spec = types[name]
        kind = spec["type"]
        if kind in ("INTEGER", "ENUMERATED"):
            return "int64_t"
        if kind == "BOOLEAN":
            return "bool"
        if kind == "BIT STRING":
            return "std::vector<bool>"
        if kind == "SEQUENCE OF":
            return f'std::vector<{data_type(spec["element"]["type"])}>'
        if kind in types:
            return data_type(kind)
        if kind not in ("CHOICE", "SEQUENCE"):
            raise ValueError(kind)
        generated[name] = name
        choice = kind == "CHOICE"
        fields, preamble, body, alternatives = [], [], [], []
        members = []
        for field in spec["members"]:
            if field and "components-of" in field:
                members.extend(m for m in types[field["components-of"]]["members"] if m)
            elif field:
                members.append(field)
        if None in spec["members"]:
            assert spec["members"][-1] is None
            preamble.append("c.root();")
        for field in members:
            key, ref = field["name"], field["type"]
            definition = types[ref]
            base = definition["type"]
            cpp = data_type(ref)
            optional = choice or field.get("optional")
            default = ""
            if base in ("INTEGER", "ENUMERATED"):
                if base == "INTEGER":
                    bounds = definition["restricted-to"]
                    low, high = bounds[0]
                    labels = definition.get("named-numbers", {})
                else:
                    bounds = definition["values"]
                    labels = dict(v for v in bounds if v)
                    low, high = 0, len(labels) - 1
                    assert list(labels.values()) == list(range(high + 1))
                initial = labels.get(field.get("default", "unavailable"), low)
                if name == "ItsPduHeader":
                    initial = {"protocolVersion": 3, "messageId": 16}.get(key, initial)
                default = f" = {initial}"
            elif base == "BOOLEAN":
                default = " = false"
            elif base == "BIT STRING":
                default = f' = std::vector<bool>({definition["size"][0]})'
            if optional:
                fields.append(f"std::optional<{cpp}> {key};")
                if choice:
                    alternatives.append(key)
                else:
                    preamble.append(f"c.presence({key});")
            else:
                fields.append(f"{cpp} {key}{default};")
            arg = f"*{key}" if optional else key
            if base in ("INTEGER", "ENUMERATED"):
                fn = "integer"
                if None in bounds:
                    fn = "extendedInteger" if base == "INTEGER" else "extendedEnum"
                call = f"c.{fn}({arg}, {low}, {high});"
            elif base == "BOOLEAN":
                call = f"c.boolean({arg});"
            elif base in ("BIT STRING", "SEQUENCE OF"):
                size = field.get("size", definition["size"])
                low, high = (size[0], size[0]) if base == "BIT STRING" else size[0]
                call = f'c.elements({arg}, {low}, {high}, {str(None in size).lower()});'
            else:
                call = f"{key}{'->' if optional else '.'}transfer(c);"
            if "default" in field:
                preamble.append(f"bool has_{key} = c.flag({key} != {initial});")
                body.extend([f"if (has_{key})", "    " + call])
            elif optional:
                body.extend([f"if ({key})", "    " + call])
            else:
                body.append(call)
        if choice:
            preamble.append("c.choice(" + ", ".join(alternatives) + ");")
        lines = [f"struct {name}", "{"] + ["    " + line for line in fields]
        lines += ["", "    template<typename Codec> void transfer(Codec& c)", "    {"]
        lines += ["        " + line for line in preamble + body] + ["    }", "};", ""]
        blocks.extend(lines)
        return name

    data_type("VAM")
    return "\n".join(blocks)


if __name__ == "__main__":
    checkout = Path(sys.argv[1])
    cdd = module(checkout / "cdd/ETSI-ITS-CDD.asn", "5b256fd75281a1403d8c6293409d59096f946faefa784ff99461c98f2c7d72b6")
    vam = module(checkout / "VAM-PDU-Descriptions.asn", "a49ee1e97eb34eb1509219aad91e1f224db8b327b5ddbd4763aec8a193c7deff")
    parsed = asn1tools.parse_string(cdd + "\n" + vam)
    definitions = {k: v for mod in parsed.values() for k, v in mod["types"].items()}
    license_text = (checkout / "LICENSE").read_text().replace("Copyright 2020 ETSI", "Copyright 2019, 2020 ETSI")
    notice = "\n".join("// " + s.rstrip() if s.strip() else "//" for s in license_text.splitlines())
    print(f"""// Generated by _scripts/generate-vam.py from ETSI TS 103 300-3 V2.4.1 Annex A
// and its pinned CDD submodule. See doc/project/design/its-g5-vam.md.
// SPDX-License-Identifier: BSD-3-Clause
{notice}

#ifndef __RODAS_VAMTYPES_H
#define __RODAS_VAMTYPES_H

#include <cstdint>
#include <optional>
#include <vector>

namespace inet::its::vam {{

{generate(definitions)}
}} // namespace inet::its::vam

#endif""")
