"""Open each graph in GNU Radio 3.10, list settings that would be lost, and generate its program."""
import glob
import os
import shutil
from gnuradio import gr
from gnuradio.grc.core.platform import Platform
from gnuradio.grc.converter import flow_graph as conv

platform = Platform(name='check', prefs=gr.prefs(), version=gr.version(),
                    version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()))
platform.build_library()
for f in sorted(glob.glob('smoke/graphs/*.grc')):
    n = os.path.basename(f)[:-4]
    data = conv.from_xml(f)
    fg = platform.make_flow_graph(f)
    fg.rewrite()
    fg.validate()
    blocks = fg.blocks[1:]                    # the first one is the options block
    assert len(blocks) == len(data['blocks'])
    lost = []
    for old, new in zip(data['blocks'], blocks):
        assert old['name'] == new.name
        lost += ['%s.%s=%s' % (old['id'], k, v) for k, v in old['parameters'].items()
                 if v and new.enabled and k not in new.params and k != 'bus_conns']
    kept = {(c.source_block.name, c.sink_block.name, c.source_port.key, c.sink_port.key) for c in fg.connections}
    for c in data['connections']:
        if (c[0], c[2], c[1], c[3]) not in kept:
            print('G|%s|connection not kept: %s' % (n, list(c)))
    print('G|%s|valid=%s|connections=%d/%d|lost=%s' % (n, fg.is_valid(), len(fg.connections), len(data['connections']), '; '.join(lost)))
    out = '/tmp/g/' + n
    os.makedirs(out)
    g = platform.Generator(fg, out)
    g.write()
    os.makedirs('smoke/out', exist_ok=True)
    shutil.copy(g.file_path, 'smoke/out/%s.py' % n)
