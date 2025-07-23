'''
Module includes class for handling localisation.
'''

import os
import re

class Localisation:
    '''
    Class for handling localisation.
    '''
    def __init__(self, game_directory):
        self.localisation = {}

        for sub_dir in ("localisation/replace", "localisation"):
            dir_iter = game_directory.paths(sub_dir)

            if sub_dir == "localisation":
                dir_iter = reversed(list(dir_iter))

            for directory in dir_iter:
                for filename in os.listdir(directory):
                    file_path = os.path.join(directory, filename)

                    if file_path.endswith("_l_english.yml"):
                        with open(file_path, encoding="utf-8-sig") as fp:
                            content = re.sub("#.*", "", fp.read())

                            for match in re.finditer(r'(\S+):\d*\s*"(.*)"', content):
                                key = match.group(1)
                                value = match.group(2)

                                if key not in self.localisation:
                                    self.localisation[key] = value

    def __getitem__(self, keyname, value=None):
        return self.localisation.get(keyname, value)

    def __getattr__(self, key):
        return getattr(self.localisation, key)
