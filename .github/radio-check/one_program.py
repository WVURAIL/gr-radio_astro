#!/usr/bin/env python3
"""Start one telescope program and use it as an observer would. run_programs.py calls this.

After the start it types a new frequency, an observer and a telescope, and starts the recording.
"""
import importlib.util
import os
import sys

name, observer, telescope = sys.argv[1:4]
sys.argv = [name]
sys.path.insert(0, os.getcwd())
spec = importlib.util.spec_from_file_location(name, name + '.py')
module = importlib.util.module_from_spec(spec)
sys.modules[name] = module
spec.loader.exec_module(module)


class Program(getattr(module, name)):
    def start(self, *args):
        super().start(*args)
        if hasattr(module, 'Qt'):
            module.Qt.QTimer.singleShot(1500, self.use)    # the window needs a moment
        else:
            self.use()

    def use(self):
        self.set_Frequency(self.get_Frequency() + 2e5)
        for setting, value in (('observer', observer), ('Observer', observer), ('Telescope', telescope),
                               ('Record', 1), ('EventMode', 1)):
            if hasattr(self, 'set_' + setting):
                getattr(self, 'set_' + setting)(value)


Program.__name__ = name
module.main(top_block_cls=Program)
