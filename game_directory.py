'''
Module includes a class for dealing with overlapping game directories, e.g. when playing with mods.
'''

import os
import re

class GameDir:
    '''
    Create an object that handles different directories and mod load-orders.
    '''
    def __init__(self, directories):
        self.dirs = directories
        self.replaced_paths = {}

        if not isinstance(self.dirs, list):
            raise TypeError("'directories' must be a list")

        for directory in self.dirs:
            if not os.path.isdir(directory):
                raise FileNotFoundError(f"directory could not be found: {directory!r}")

            self.replaced_paths[directory] = []
            descriptor_path = os.path.join(directory, "descriptor.mod")

            if os.path.isfile(descriptor_path):
                with open(descriptor_path, encoding="ansi") as fp:
                    content = fp.read()

                    for match in re.finditer(r'replace_path="([^"]*)"', content):
                        self.replaced_paths[directory].append(match.group(1))

    def get_dir(self, name):
        '''
        Returns first matching directory found while iterating over the included directories.
        '''
        for directory in self.dirs:
            dir_path = os.path.join(directory, name)

            if os.path.isdir(dir_path):
                return dir_path

        raise FileNotFoundError(f"could not find: {name!r}")

    def get_path(self, name):
        '''
        Returns first matching file found while iterating over the included directories.
        '''
        for directory in self.dirs:
            file_path = os.path.join(directory, name)

            if os.path.isfile(file_path):
                return file_path

        raise FileNotFoundError(f"could not find: {name!r}")

    def __iter__(self):
        return (directory for directory in self.dirs)

    def paths(self, path):
        '''
        Returns iterator of directories in "self.dirs".
        '''
        for directory in self.dirs:
            full_path = os.path.join(directory, path)

            if os.path.isdir(full_path):
                yield full_path

            if path in self.replaced_paths[directory]:
                break

    def files(self, path, reverse=False):
        '''
        Returns iterator of file paths.
        '''
        files = {}

        if reverse is True:
            iterator = list(self.paths(path))
            iterator.reverse()
        elif reverse is False:
            iterator = self.paths(path)

        for directory in iterator:
            for file in os.listdir(directory):
                if file not in files:
                    files[file] = directory

        return (os.path.join(path, file) for file, path in files.items())
