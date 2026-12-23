import importlib.util, os, sys
name = sys.argv[1]; sys.argv = [name]; sys.path.insert(0, os.getcwd())
spec = importlib.util.spec_from_file_location(name, name + ".py"); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
cls = getattr(m, name)
class Run(cls):
    def start(self, *a):
        super().start(*a)
        def go():
            for s in ("set_Record", "set_EventMode"):
                if hasattr(self, s): getattr(self, s)(1)
        if hasattr(m, "Qt"): m.Qt.QTimer.singleShot(1500, go)
        else: go()
Run.__name__ = name
m.main(top_block_cls=Run)
