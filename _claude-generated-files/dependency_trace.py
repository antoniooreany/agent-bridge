#!/usr/bin/env python3
"""
dependency_trace.py

Recursively traces local C# type dependencies starting from one or more
entry-point files, and flags any file reachable from those entry points
that imports or references a banned namespace/type (System.Drawing,
System.Windows.Forms, System.Media, Stripe, System.IO, etc).

IMPORTANT — what this tool is and isn't:
This is a conservative, regex-based scanner, NOT a Roslyn/AST-based C#
analyzer. It will have false positives (banned string inside an unrelated
identifier or a false comment match) and, more importantly, can have false
negatives: reflection, dynamic dispatch, partial classes split across files
outside --root, conditional compilation blocks, or generic constraints can
all hide a real dependency from a regex. Treat "SAFE" as "no evidence
found by this scan", not as a formal proof. Manually read every file in
the final safe-list before wiring it into a Code/ junction.

Direction of the trace:
The scan walks FORWARD from your entry points (GameManager.cs,
ArcadeController.cs, ...) — i.e. "what does this file need in order to
compile". That is the direction that actually matters for whether the
projected Code/ subset compiles. It does NOT check "is this file also
used by something in Infrastructure" — a file can be referenced by
Infrastructure and still be perfectly safe to project, because only
inbound (forward) dependencies affect compilation of what you're
projecting into Code/.

Usage:
    python dependency_trace.py --root src \
        --entry Application/Services/GameManager.cs \
        --entry Application/Controllers/ArcadeController.cs

    python dependency_trace.py --root src --entry ... --json report.json
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque

BANNED_NAMESPACES = [
    "System.Drawing",
    "System.Windows.Forms",
    "System.Media",
    "Stripe",
    "System.IO",
]

CS_TYPE_DECL_RE = re.compile(
    r'\b(?:class|interface|struct|enum|record)\s+([A-Za-z_][A-Za-z0-9_]*)'
)
USING_RE = re.compile(r'^\s*using\s+(?:static\s+)?([A-Za-z0-9_.]+)\s*;', re.MULTILINE)
COMMENT_LINE_RE = re.compile(r'//.*$', re.MULTILINE)
COMMENT_BLOCK_RE = re.compile(r'/\*.*?\*/', re.DOTALL)
STRING_LITERAL_RE = re.compile(r'"(?:[^"\\]|\\.)*"')


def strip_comments_and_strings(text):
    """Remove comments and string literals so banned words inside them don't
    trigger false positives (still crude, but reduces obvious noise)."""
    text = COMMENT_BLOCK_RE.sub(' ', text)
    text = COMMENT_LINE_RE.sub(' ', text)
    text = STRING_LITERAL_RE.sub('""', text)
    return text


def find_cs_files(root):
    files = []
    for dirpath, _, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith('.cs'):
                files.append(os.path.join(dirpath, fn))
    return files


def build_index(root):
    """
    Returns:
      type_to_file: dict[type_name] -> file_path (first definition wins;
                    good enough for this purpose, partials just collapse)
      file_info: dict[file_path] -> {
          'clean': text w/o comments/strings,
          'usings': set of namespaces,
          'types_declared': set of type names declared in this file,
      }
    """
    type_to_file = {}
    file_info = {}

    for path in find_cs_files(root):
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            raw = f.read()
        clean = strip_comments_and_strings(raw)
        usings = set(USING_RE.findall(clean))
        types_declared = set(CS_TYPE_DECL_RE.findall(clean))

        file_info[path] = {
            'clean': clean,
            'usings': usings,
            'types_declared': types_declared,
        }
        for t in types_declared:
            type_to_file.setdefault(t, path)

    return type_to_file, file_info


def direct_banned_hits(file_info_entry):
    """Namespaces imported OR literal banned-string mentions (fully-qualified
    use without a matching `using`)."""
    hits = set()
    usings = file_info_entry['usings']
    clean = file_info_entry['clean']

    for banned in BANNED_NAMESPACES:
        if any(u == banned or u.startswith(banned + '.') for u in usings):
            hits.add(f"using:{banned}")
        elif banned in clean:
            hits.add(f"literal-reference:{banned}")
    return hits


def local_type_references(file_info_entry, type_to_file, self_path):
    """Which locally-known types does this file's body reference
    (whole-word match against every type name we found anywhere under
    --root)?"""
    clean = file_info_entry['clean']
    referenced_files = set()
    for type_name, def_path in type_to_file.items():
        if def_path == self_path:
            continue
        if re.search(r'\b' + re.escape(type_name) + r'\b', clean):
            referenced_files.add(def_path)
    return referenced_files


def trace(root, entry_relpaths):
    type_to_file, file_info = build_index(root)

    entry_paths = []
    for rel in entry_relpaths:
        p = os.path.join(root, rel)
        if p not in file_info:
            print(f"[WARN] Entry point not found or has no parsed type decls: {p}", file=sys.stderr)
        entry_paths.append(p)

    visited = {}
    queue = deque(entry_paths)
    edges = defaultdict(set)  # file -> set(files it references)

    while queue:
        current = queue.popleft()
        if current in visited or current not in file_info:
            continue
        visited[current] = True

        deps = local_type_references(file_info[current], type_to_file, current)
        edges[current] = deps
        for d in deps:
            if d not in visited:
                queue.append(d)

    direct_violations = {}
    for path in visited:
        hits = direct_banned_hits(file_info[path])
        if hits:
            direct_violations[path] = hits

    # A file is "blocked" if it, or anything it transitively depends on, is a direct violator
    blocked = set(direct_violations.keys())
    changed = True
    while changed:
        changed = False
        for path, deps in edges.items():
            if path in blocked:
                continue
            if deps & blocked:
                blocked.add(path)
                changed = True

    safe = set(visited.keys()) - blocked

    return {
        'entry_points': entry_paths,
        'visited_count': len(visited),
        'edges': {
            os.path.relpath(k, root): sorted(os.path.relpath(v, root) for v in vs)
            for k, vs in edges.items()
        },
        'direct_violations': {
            os.path.relpath(k, root): sorted(v) for k, v in direct_violations.items()
        },
        'blocked': sorted(os.path.relpath(p, root) for p in blocked),
        'safe': sorted(os.path.relpath(p, root) for p in safe),
    }


def main():
    ap = argparse.ArgumentParser(
        description="Trace local C# dependencies from entry points and flag banned-namespace reachability."
    )
    ap.add_argument('--root', required=True, help='Root source directory (e.g. src)')
    ap.add_argument('--entry', action='append', required=True,
                     help='Entry point file, relative to --root. Repeatable.')
    ap.add_argument('--json', help='Optional path to also write a JSON report')
    args = ap.parse_args()

    report = trace(args.root, args.entry)

    print("=" * 70)
    print(f"Entry points: {len(report['entry_points'])}")
    print(f"Files reached (transitive closure): {report['visited_count']}")
    print("=" * 70)

    if report['direct_violations']:
        print("\n[BLOCKED - DIRECT VIOLATIONS]")
        for path, hits in sorted(report['direct_violations'].items()):
            print(f"  {path}")
            for h in sorted(hits):
                print(f"      -> {h}")
    else:
        print("\n[No direct banned-namespace violations found]")

    transitive_only = sorted(set(report['blocked']) - set(report['direct_violations'].keys()))
    if transitive_only:
        print("\n[BLOCKED - TRANSITIVE (depends on a blocked file)]")
        for path in transitive_only:
            deps = report['edges'].get(path, [])
            offending = sorted(set(deps) & set(report['blocked']))
            print(f"  {path}")
            for o in offending:
                print(f"      -> depends on blocked: {o}")

    print(f"\n[SAFE - {len(report['safe'])} files, no evidence of banned dependencies]")
    for path in report['safe']:
        print(f"  {path}")

    print(
        "\nReminder: regex-based heuristic scan, not a compiler. Manually review "
        "every SAFE file before wiring it into a Code/ junction, especially for "
        "reflection, dynamic types, #if blocks, or partial classes defined outside --root."
    )

    if args.json:
        with open(args.json, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        print(f"\nJSON report written to {args.json}")


if __name__ == '__main__':
    main()
