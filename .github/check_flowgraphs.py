#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate every flowgraph under examples/ and check the result. No receiver is used.

It uses the block definitions in grc/ here, not an installed copy. A program saved next to its
flowgraph must make, connect and change the blocks in the same way as a newly generated one.
"""
import argparse
import ast
import contextlib
import multiprocessing
import os
from pathlib import Path
import re
import sys
import tempfile
import types
import yaml

ROOT = Path(__file__).resolve().parents[1]
OPTIONAL = {"osmosdr_": "gr-osmosdr", "rtlsdr_": "gr-osmosdr", "limesdr_": "gr-limesdr", "sdrplay3_": "gr-sdrplay3",
            "bokehgui_": "gr-bokehgui", "variable_bokehgui_": "gr-bokehgui"}
OLD_NAMES = {path.name[:-len(".block.yml")] for path in (ROOT / "grc/deprecated").glob("*.block.yml")}
RECEIVERS = "osmosdr|rtlsdr|soapy|limesdr|sdrplay3"


@contextlib.contextmanager
def quiet():
    """Hide what GNU Radio and the drivers print. Errors are reported at the end."""
    sys.stdout.flush()
    sys.stderr.flush()
    saved = os.dup(1), os.dup(2)
    with open(os.devnull, "w") as null:
        os.dup2(null.fileno(), 1)
        os.dup2(null.fileno(), 2)
    try:
        yield
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        for number, copy in enumerate(saved, 1):
            os.dup2(copy, number)
            os.close(copy)


def make_platform():
    """Load the installed blocks, with the definitions in grc/ in place of an installed gr-radio_astro."""
    from gnuradio import gr
    from gnuradio.grc.core.platform import Platform
    try:
        import bokehgui
    except ImportError:    # without it, GNU Radio makes programs with a window from the browser flowgraphs
        sys.modules["bokehgui"] = types.ModuleType("bokehgui")
    platform = Platform(version=gr.version(), prefs=gr.prefs(),
                        version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()))
    with quiet():
        platform.build_library()
    for name in [name for name in platform.blocks if name.startswith("radio_astro_")]:
        del platform.blocks[name]
    for path in sorted((ROOT / "grc").rglob("*.block.yml")):
        platform.load_block_description(yaml.safe_load(path.read_text()), str(path))
    print("GNU Radio", gr.version())
    return platform


def actions(source):
    """Return what a program does with the variables, the settings file, the receiver and the blocks of gr-radio_astro."""
    found = set()

    def add(function, node):
        text = ast.unparse(node)
        # newer versions of gr-sdrplay3 add these
        if ".set_stream_tags(" not in text:
            found.add(f"{function}: " + re.sub(r"(self\.sdrplay3_\w+\.set_\w+\(.*), False\)$", r"\1)", text))

    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        for node in ast.walk(function):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                owner, name = ast.unparse(node.func.value), node.func.attr
                if re.fullmatch(f"radio_astro|{RECEIVERS}", owner) or re.match(rf"self\.(radio_astro|{RECEIVERS})_", owner) \
                        or owner == "self" and name in ("connect", "msg_connect") \
                        or re.fullmatch(r"self\._\w+_config", owner) and name.startswith(("get", "set")):
                    add(function.name, node)
            elif isinstance(node, ast.Assign) and len(node.targets) == 2:    # self.gain = gain = 10
                add(function.name, node)
    return found


def blocks_in(path):
    """Return the options of a flowgraph and the types of its blocks, without the disabled ones."""
    try:
        graph = yaml.safe_load(path.read_text())
    except yaml.YAMLError as error:
        raise ValueError(f"cannot read it: {error}") from None
    old = sorted({block["id"] for block in graph["blocks"]} & OLD_NAMES)
    if old:
        raise ValueError("it still uses " + ", ".join(old))
    return graph["options"]["parameters"], {block["id"] for block in graph["blocks"]
                                            if block["states"]["state"] not in (False, "disabled")}


def check_imports(source):
    """Raise ValueError if a program imports two modules under one name: it stops at the start on some versions."""
    imported = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for name in node.names:
                module = name.name if isinstance(node, ast.Import) else f"{node.module}.{name.name}"
                other = imported.setdefault(name.asname or name.name, module)
                if other != module:
                    raise ValueError(f"it imports {other} and {module} under the same name")


def check(platform, path, folder):
    """Generate one flowgraph in the folder. Raise ValueError with the reason if something is wrong."""
    from gnuradio.grc.core import Messages
    options, used = blocks_in(path)
    missing = sorted(used - platform.blocks.keys())
    if missing:
        raise ValueError("no definition for " + ", ".join(missing))
    messages = []
    Messages.register_messenger(messages.append)
    with quiet():
        graph, program = platform.load_and_generate_flow_graph(str(path), folder)
    if graph is None:
        raise ValueError("GNU Radio cannot generate it: " + "".join(messages)[-600:].strip())
    if len(list(graph.connections)) != len(yaml.safe_load(path.read_text())["connections"]):
        raise ValueError("GNU Radio leaves out a connection, because it does not find its block or port")
    program = Path(getattr(program, "file_path", program))    # GNU Radio 3.10.12 returns the generator
    source = program.read_text()
    compile(source, program.name, "exec")
    check_imports(source)
    saved = path.with_suffix(".py")
    if saved.exists():
        if options["id"] != path.stem:
            raise ValueError(f"its ID is {options['id']}, so GNU Radio does not write {saved.name}")
        new, old = actions(source), actions(saved.read_text())
        if new != old:
            raise ValueError(f"{saved.name} is different. Generate it again.\n    only in the flowgraph: "
                             + "; ".join(sorted(new - old)[:5]) + "\n    only in the program: "
                             + "; ".join(sorted(old - new)[:5]))
    return program


def check_quietly(path):
    """Return the result for one flowgraph, in one of the parallel processes."""
    try:
        with tempfile.TemporaryDirectory() as folder:
            check(check_quietly.platform, path, folder)
    except Exception as error:
        return f"{type(error).__name__}: {error}" if not isinstance(error, ValueError) else str(error)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", type=Path, help="flowgraphs to check (default: all under examples/)")
    parser.add_argument("--all", action="store_true",
                        help="fail, instead of skipping, when a receiver package is missing")
    args = parser.parse_args()
    platform = make_platform()
    everything = sorted((ROOT / "examples").rglob("*.grc"))
    paths = [path.resolve() for path in args.paths] or everything
    failed, skipped, ordinary = {}, {}, []
    with tempfile.TemporaryDirectory() as folder:
        platform.config.hier_block_lib_dir = folder
        used = {}
        for path in sorted({*everything, *paths}):
            try:
                options, used[path] = blocks_in(path)
                if options.get("generate_options", "").startswith("hb"):    # others use these, so they come first
                    definition = check(platform, path, folder).with_suffix(".block.yml")
                    platform.load_block_description(yaml.safe_load(definition.read_text()), str(definition))
            except ValueError as error:
                failed[path] = str(error)
        for path in paths:
            missing = used.get(path, set()) - platform.blocks.keys()
            packages = {package for prefix, package in OPTIONAL.items() for name in missing if name.startswith(prefix)}
            if missing and not args.all and all(name.startswith(tuple(OPTIONAL)) for name in missing):
                skipped[path] = "needs " + " and ".join(sorted(packages))
            elif path not in failed:
                ordinary.append(path)
        check_quietly.platform = platform    # the processes start as copies of this one
        with multiprocessing.get_context("fork").Pool(os.cpu_count()) as pool:
            results = pool.map(check_quietly, ordinary, chunksize=1)
        failed.update((path, error) for path, error in zip(ordinary, results) if error)
    for path in sorted({*paths, *failed}):
        name = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        print(*(("FAIL", name, failed[path]) if path in failed else ("SKIP", name, skipped[path]) if path in skipped
                else ("PASS", name)))
    print(f"{len({*paths, *failed}) - len(failed) - len(skipped)} passed, {len(failed)} failed, {len(skipped)} skipped.")
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
