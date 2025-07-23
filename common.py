'''
Module includes classes that read and collect data found in the "common" folder of EU4.
'''

import re
import os

from paradoxscript_to_json import ParadoxScript

class _CommonDict:
    def __init__(self):
        self._dictionary = {}

    def __getattr__(self, key):
        return getattr(self._dictionary, key)

    def __getitem__(self, key):
        return self._dictionary[key]

    def __contains__(self, key):
        return key in self._dictionary

class Buildings(_CommonDict):
    '''
    Creates an object that handles in-game buildings, as defined in "common/buildings/".
    '''
    def __init__(self, game_directory):
        super().__init__()
        self.forts = {}

        for file_path in game_directory.files("common/buildings"):
            ps = ParadoxScript(file_path)

            for building in ps.get_keys():
                self._dictionary[building] = {}

                for attribute in ps.get_keys(building):
                    self._dictionary[building][attribute] = ps.get_value(building, attribute)

    def get_forts(self):
        '''
        Returns a dict of all buildings with "fort_level" modifiers.
        '''
        if self.forts:
            return self.forts

        for building, attributes in self._dictionary.items():
            for modifier in attributes.get("modifier", []):
                if "fort_level" in modifier:
                    self.forts[building] = modifier["fort_level"] # e.g. { "fort_15th": 2 }
                    break

        return self.forts

class Countries(_CommonDict):
    '''
    Creates an object that handles in-game countries(/tags), as defined in "common/country_tags/".
    '''
    def __init__(self, game_directory):
        super().__init__()

        for file_path in game_directory.files("common/country_tags", reverse=True):

            with open(file_path, encoding="ansi") as fp:
                content = re.sub("#.*", "", fp.read())

                for match in re.finditer(r'(\S{3})\s*=\s*"(.*)"', content):
                    tag = match.group(1)
                    country_file = match.group(2)

                    if tag not in self._dictionary:
                        country_file_path = game_directory.get_path(
                            os.path.join("common", country_file)
                        )

                        with open(country_file_path, encoding="ansi") as country_fp:
                            country_content = country_fp.read()

                            color_match = re.search(r'^color\s*=\s*{\s*(\d+)\s*(\d+)\s*(\d+)\s*}',
                                                    country_content,
                                                    flags=re.MULTILINE)

                            if color_match:
                                color = (int(color_match.group(1)),
                                         int(color_match.group(2)),
                                         int(color_match.group(3)))
                            else:
                                color = (0, 0, 0)

                            self._dictionary[tag] = {}
                            self._dictionary[tag]["country_file"] = country_file
                            self._dictionary[tag]["color"] = color
                    else:
                        print("Duplicate tag found:", tag, "-", country_file)

class Cultures(_CommonDict):
    '''
    Creates an object that handles in-game cultures, as defined in "common/cultures/".
    '''
    def __init__(self, game_directory):
        super().__init__()
        self.culture_groups = {}

        for file_path in game_directory.files("common/cultures"):
            ps = ParadoxScript(file_path)

            for culture_group in ps.get_keys():
                if culture_group not in self.culture_groups:
                    self.culture_groups[culture_group] = list(ps.get_keys(culture_group))

                for culture in ps.get_keys(culture_group):
                    if culture not in self._dictionary:
                        self._dictionary[culture] = { "culture_group": culture_group }

                    primary = ps.get_value(culture_group, culture, "primary")

                    if primary and "primary" not in self._dictionary[culture]:
                        self._dictionary[culture]["primary"] = primary

class Governments(_CommonDict):
    '''
    Creates an object that handles in-game governments and reforms,
    as defined in "common/governments/00_governments.txt".
    '''
    def __init__(self, game_directory):
        super().__init__()

        ps = ParadoxScript(game_directory.get_path("common/governments/00_governments.txt"))

        for government in ps.get_keys():
            if government == "pre_dharma_mapping":
                continue

            government_name = government
            government = ParadoxScript(elements=ps.get_value(government))
            government_reforms = government.get_value("reform_levels")

            self._dictionary[government_name] = {}

            if government_reforms:
                government_reforms = ParadoxScript(elements=government_reforms)

                for reform_levels in government_reforms.get_keys():
                    reform_level_name = reform_levels
                    reform_levels = ParadoxScript(
                        elements=government_reforms.get_value(reform_levels)
                    )
                    reform_levels = reform_levels.get_value("reforms")

                    self._dictionary[government_name][reform_level_name] = reform_levels

class ProvinceNames(_CommonDict):
    '''
    Creates an object that handles in-game dynamic province names,
    as defined in "common/province_names/".
    '''
    def __init__(self, game_directory):
        super().__init__()

        for file_path in game_directory.files("common/province_names"):
            key = os.path.basename(file_path).replace(".txt", "")

            with open(file_path, encoding="ansi") as fp:
                content = re.sub("#.*", "", fp.read())

                for match in re.finditer(r'(\d+)\s*=\s*(?:(?:"(.*)")|(?:{\s*"(.*)"\s*"(.*)"\s*}))',
                                         content):
                    province_id = int(match.group(1))

                    if province_id not in self._dictionary:
                        self._dictionary[province_id] = {}

                    if match.group(2):
                        self._dictionary[province_id][key] = (match.group(2), "")
                    else:
                        self._dictionary[province_id][key] = (match.group(3), match.group(4))

class Religions(_CommonDict):
    '''
    Creates an object that handles in-game religions, as defined in "common/religions/".
    '''
    def __init__(self, game_directory):
        super().__init__()

        for file_path in game_directory.files("common/religions"):
            ps = ParadoxScript(file_path)

            for religion_group in ps.get_keys():
                for religion in ps.get_keys(religion_group):
                    color = ps.get_value(religion_group, religion, "color")

                    if (color and
                        isinstance(color, list) and
                        len(color) == 3 and
                        religion not in self._dictionary):

                        self._dictionary[religion] = tuple(color)
