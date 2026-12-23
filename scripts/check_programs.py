#!/usr/bin/env python3
"""Generate every flowgraph, and check that the saved program next to it uses the blocks in the same way."""
import argparse
import ast
from pathlib import Path
import re
import tempfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
PLUGINS = {"sdrplay3_": "gr-sdrplay3", "bokehgui_": "gr-bokehgui", "variable_bokehgui_": "gr-bokehgui"}


def block_calls(source):
    """Return the calls that make a block of this package or a receiver, or change one of its settings."""
    calls = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            call, owner = ast.unparse(node), ast.unparse(node.func.value)
            if re.match(r"(lightwork|osmosdr|soapy|sdrplay3)$", owner) \
                    or re.match(r"self\.(radio_astro|osmosdr|rtlsdr|soapy|sdrplay3)_\w+$", owner):
                calls.add(re.sub(r", False\)$", ")", call))    # newer gr-sdrplay3 versions add this default
    return {call for call in calls if "set_stream_tags" not in call}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="flowgraph names, for example NsfIntegrate24 (default: all)")
    parser.add_argument("--all", action="store_true", help="fail, instead of skipping, when a receiver plugin is missing")
    args = parser.parse_args()
    from gnuradio import gr
    from gnuradio.grc.core.platform import Platform
    platform = Platform(version=gr.version(), prefs=gr.prefs(),
                        version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()))
    platform.build_library()
    for path in sorted((ROOT / "grc").glob("*.block.yml")):    # check these definitions, not an installed copy
        definition = yaml.safe_load(path.read_text())
        platform.blocks.pop(definition["id"], None)
        platform.load_block_description(definition, str(path))
    paths = [ROOT / "programs" / f"{name}.grc" for name in args.names] or sorted((ROOT / "programs").glob("*.grc"))
    failed, skipped = [], []
    for path in paths:
        graph = yaml.safe_load(path.read_text())
        used = {block["id"] for block in graph["blocks"] if block["states"]["state"] not in (False, "disabled")}
        missing = used - platform.blocks.keys()
        plugins = {plugin for prefix, plugin in PLUGINS.items() for block in missing if block.startswith(prefix)}
        if missing and not args.all and all(block.startswith(tuple(PLUGINS)) for block in missing):
            skipped.append(path.name)
            print("SKIP", path.name, "needs", " and ".join(sorted(plugins)))
            continue
        try:
            if missing:
                raise ValueError("no definition for " + ", ".join(sorted(missing)))
            if graph["options"]["parameters"]["id"] != path.stem:
                raise ValueError("its ID is " + graph["options"]["parameters"]["id"])
            with tempfile.TemporaryDirectory() as folder:
                loaded, program = platform.load_and_generate_flow_graph(str(path), folder)
                if loaded is None:
                    raise ValueError("GNU Radio cannot generate it")
                program = Path(getattr(program, "file_path", program))    # GNU Radio 3.10.12 returns the generator
                calls = block_calls(program.read_text())
            saved = path.with_suffix(".py")
            if saved.exists() and block_calls(saved.read_text()) != calls:
                raise ValueError(f"{saved.name} differs from it: "
                                 + "; ".join(sorted(block_calls(saved.read_text()) ^ calls))[:600])
            print("PASS", path.name)
        except (ValueError, SyntaxError) as error:
            failed.append(path.name)
            print("FAIL", path.name, error)
    print(f"GNU Radio {gr.version()}: {len(paths) - len(skipped) - len(failed)} passed, {len(failed)} failed, "
          f"{len(skipped)} skipped. No receiver was used.")
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
