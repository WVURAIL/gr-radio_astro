#!/usr/bin/env python3
"""Generate and syntax-check flowgraphs without opening a receiver."""
import argparse
import json
from pathlib import Path
import tempfile
import yaml


def missing_blocks(platform, path):
    data = platform.parse_flow_graph(str(path))
    required = {block["id"] for block in data["blocks"]
                if block.get("states", {}).get("state", "enabled") not in (False, "disabled")}
    return sorted(required - platform.blocks.keys())


def check_graph(platform, path, output):
    missing = missing_blocks(platform, path)
    if missing:
        raise ValueError("Missing block definitions: " + ", ".join(missing)
                         + ". Install receiver plugins and set GRC_BLOCKS_PATH for DSPIRA blocks.")
    platform.config.hier_block_lib_dir = str(output)
    graph, generated = platform.load_and_generate_flow_graph(str(path), str(output))
    if graph is None:
        raise ValueError("GNU Radio generation failed")
    generated = Path(getattr(generated, "file_path", generated))    # GNU Radio 3.10.12 returns the generator
    compile(generated.read_text(), str(generated), "exec")
    if graph.get_option("generate_options").startswith("hb"):
        definition = generated.with_suffix(".block.yml")
        platform.load_block_description(yaml.safe_load(definition.read_text()), str(definition))
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--examples", action="store_true", help="Include examples previously checked successfully")
    parser.add_argument("--all", action="store_true", help="Fail, instead of skipping, when a receiver plugin is missing")
    args = parser.parse_args()
    from gnuradio import gr
    from gnuradio.grc.core.platform import Platform
    platform = Platform(version=gr.version(),
                        version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()),
                        prefs=gr.prefs())
    platform.build_library()
    root = Path(__file__).resolve().parents[1]
    for definition in sorted((root / "grc").glob("*.block.yml")):    # check these, not an installed copy
        data = yaml.safe_load(definition.read_text())
        platform.blocks.pop(data["id"], None)
        platform.load_block_description(data, str(definition))
    needs = {root / entry["path"]: entry["needs"] for folder in ("applications", "examples")
             for entry in json.loads((root / folder / "catalog.json").read_text()) if "needs" in entry}
    paths = args.paths or sorted((root / "applications").rglob("*.grc"))
    if args.examples:
        catalog = json.loads((root / "examples/catalog.json").read_text())
        paths += [root / entry["path"] for entry in catalog if entry["generation"] == "passed"]
    paths = sorted(dict.fromkeys(paths), key=lambda path: not platform.parse_flow_graph(str(path))[
        "options"]["parameters"].get("generate_options", "").startswith("hb"))
    print("GNU Radio", gr.version())
    failed, skipped = [], []
    with tempfile.TemporaryDirectory() as temporary:
        for index, path in enumerate(paths):
            plugins = needs.get(path.resolve(), [])
            missing = missing_blocks(platform, path)
            if plugins and missing and not args.all and not any(name.startswith("radio_astro_") for name in missing):
                skipped.append(path.name)
                print("SKIP", path.name, "needs", " and ".join(plugins))
                continue
            output = Path(temporary) / str(index)
            output.mkdir()
            try:
                check_graph(platform, path.resolve(), output)
                print("PASS", path.name)
            except (ValueError, SyntaxError) as error:
                failed.append(path.name)
                print("FAIL", path.name, error)
    checked = len(paths) - len(skipped)
    print(f"{checked - len(failed)}/{checked} flowgraphs generated and syntax-checked, {len(skipped)} skipped. Receiver operation is not tested.")
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
