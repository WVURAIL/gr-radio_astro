import glob
import os
import shutil
from gnuradio import gr
from gnuradio.grc.core.platform import Platform

platform = Platform(name='check', prefs=gr.prefs(), version=gr.version(),
                    version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()))
platform.build_library()
for kind in ('old', 'new'):
    for f in sorted(glob.glob('smoke/%s/*.grc' % kind)):
        n = os.path.basename(f)[:-4]
        fg = platform.make_flow_graph(f)
        fg.rewrite()
        fg.validate()
        out = '/tmp/g/%s/%s' % (kind, n)
        os.makedirs(out)
        g = platform.Generator(fg, out)
        g.write()
        shutil.copy(g.file_path, 'smoke/out_%s/%s.py' % (kind, n))
        print('G|%s|%s|valid=%s' % (kind, n, fg.is_valid()))
