import importlib.util, os, sys
name = sys.argv[1]; sys.argv = [name]; sys.path.insert(0, os.getcwd())
spec = importlib.util.spec_from_file_location(name, name + ".py"); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
cls = getattr(m, name)
class Run(cls):
    def start(self, *a):
        super().start(*a)
        def go():
            # what a student types in the window
            self.set_Frequency(self.get_Frequency() + 2e5)
            for s in ("set_observer", "set_Observer"):
                if hasattr(self, s): getattr(self, s)("Ada Lovelace")
            if hasattr(self, "set_Telescope"): self.set_Telescope("School horn")
            for s in ("set_Record", "set_EventMode"):
                if hasattr(self, s): getattr(self, s)(1)
        if hasattr(m, "Qt"): m.Qt.QTimer.singleShot(1500, go)
        else: go()
Run.__name__ = name
m.main(top_block_cls=Run)
