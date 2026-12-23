'''
Module includes classes that read and collect data found in the "map" folder of EU4.
'''

import re

from paradoxscript_to_json import ParadoxScript

class Adjacencies:
    '''
    Creates an object that handles in-game adjacencies (crossings),
    as defined in "map/adjacencies.csv".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/adjacencies.csv")
        self.adjacencies = []

        with open(self.path, encoding="ansi") as fp:
            content = fp.readlines()

            for line in content:
                line = [x.strip() for x in line.split(";")]

                if len(line) == 9 and line[0].isnumeric() and line[1].isnumeric():
                    line[0] = int(line[0])
                    line[1] = int(line[1])
                    line[3] = int(line[3])
                    line[4] = int(line[4])
                    line[5] = int(line[5])
                    line[6] = int(line[6])
                    line[7] = int(line[7])

                    self.adjacencies.append(line)

class Area:
    '''
    Creates an object that handles in-game areas, as defined in "map/area.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/area.txt")
        self.areas = {}
        self.provinces = {}

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            for match in re.finditer(r'(\w+)\s*=\s*{\s*?(?:color\s*=\s*{(.*)}){0,1}([^{}]*?)}',
                                     content):
                area = match.group(1) # Area name

                if match.group(2):
                    color = tuple(int(x) for x in match.group(2).strip().split())
                else:
                    color = None

                provinces = [int(x) for x in match.group(3).strip().split()] # List of province IDs

                self.areas[area] = {"color": color, "provinces": provinces}

                for province_id in provinces:
                    if province_id not in self.provinces:
                        self.provinces[province_id] = area

    def get_color(self, area):
        '''Returns color of given area.'''
        if area not in self.areas:
            return ()

        return self.areas[area]["color"]

    def get_area(self, province_id):
        '''Returns area containing the given province.'''
        return self.provinces.get(province_id)

class Climate:
    '''
    Creates an object that handles impassable provinces, as defined in "map/climate.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/climate.txt")
        self.climates = {}
        self.provinces = {}

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            for match in re.finditer(r"(\S+)\s*=\s*\{([^\}]*)\}", content):
                climate = match.group(1)
                provinces = [int(province_id) for province_id in match.group(2).split()]

                self.climates[climate] = provinces

                for province_id in provinces:
                    self.provinces[province_id] = climate

    def get_climate(self, province_id):
        '''Returns climate of given province.'''
        return self.provinces.get(province_id)

class Continent:
    '''
    Creates an object that handles continents, as defined in "map/continent.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/continent.txt")
        self.continents = {}

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            for match in re.finditer(r'(\w+)\s*=\s*{([^{}]*)}', content):
                name = match.group(1)
                provinces = match.group(2).split()

                self.continents[name] = provinces

class Default:
    '''
    Creates an object that handles data found in "map/default.map" (mainly seas and lakes).
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/default.map")

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            self.width = int(re.search(r'width\s*=\s*(\d+)', content).group(1))
            self.height = int(re.search(r'height\s*=\s*(\d+)', content).group(1))
            self.max_provinces = int(re.search(r'max_provinces\s*=\s*(\d+)', content).group(1))

            # Seas:
            self.sea_starts = re.search(r'sea_starts\s*=\s*\{([\s\S]+?)\}', content)

            if self.sea_starts:
                self.sea_starts = self.sea_starts.group(1).strip()
                self.sea_starts = [int(province_id) for province_id in self.sea_starts.split()]

            # Lakes:
            self.lakes = re.search(r'lakes\s*=\s*\{([\s\S]+?)\}', content)

            if self.lakes:
                self.lakes = self.lakes.group(1).strip()
                self.lakes = [int(province_id) for province_id in self.lakes.split()]

class Definition:
    '''
    Creates an object that handles relationship between colors and province IDs,
    as defined in "map/definition.csv".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/definition.csv")

        with open(self.path, encoding="ansi") as fp:
            content = fp.readlines()
            self.province_id_to_color = {}
            self.color_to_province_id = {}

            for line in content:
                line = line.strip().split(";")

                if all(line[i].isnumeric() for i in range(4)):
                    # line = [ID, red, green, blue, 'name', 'x']
                    province_id = int(line[0])
                    color = (int(line[1]), int(line[2]), int(line[3]))

                    # Match Province ID to Color Tuple, vice versa:
                    self.province_id_to_color[province_id] = color
                    self.color_to_province_id[color] = province_id

    def get_color(self, province_id):
        '''Returns color of given province.'''
        return self.province_id_to_color.get(province_id)

    def get_province_id(self, color):
        '''Returns province of given color.'''
        return self.color_to_province_id.get(color)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self.get_color(key)

        if isinstance(key, tuple):
            return self.get_province_id(key)

        raise TypeError("index must be an integer or a tuple")

class Positions:
    '''
    Creates an object that handles in-game positions of stuff on provinces,
    as defined in "map/positions.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/positions.txt")
        self.positions = {}

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            for match in re.finditer(r'(\d+)\s*=\s*{\s*position\s*=\s*{([^}]*)}\s*rotation\s*=\s*{([^}]*)}\s*height\s*=\s*{([^}]*)}\s*}',
                                     content):
                positions = [float(x) for x in match.group(2).split()]
                rotations = [float(x) for x in match.group(3).split()]
                heights = [float(x) for x in match.group(4).split()]

                self.positions[int(match.group(1))] = {
                    "position": {
                        "city": (positions[0], positions[1]),
                        "standing_unit": (positions[2], positions[3]),
                        "province_name": (positions[4], positions[5]),
                        "port": (positions[6], positions[7]),
                        "trade_node": (positions[8], positions[9]),
                        "fighting_unit": (positions[10], positions[11]),
                        "trade_wind": (positions[12], positions[13])
                    },
                    "rotation": {
                        "city": rotations[0],
                        "standing_unit": rotations[1],
                        "province_name": rotations[2],
                        "port": rotations[3],
                        "trade_node": rotations[4],
                        "fighting_unit": rotations[5],
                        "trade_wind": rotations[6]
                    },
                    "height" : {
                        "city": heights[0],
                        "standing_unit": heights[1],
                        "province_name": heights[2],
                        "port": heights[3],
                        "trade_node": heights[4],
                        "fighting_unit": heights[5],
                        "trade_wind": heights[6]
                    }
                }

    def get_center(self, province_id):
        '''
        Returns a tuple containing x/y-coordinates for the province's center.
        '''
        if province_id not in self.positions:
            return ()

        return self.positions[province_id]["position"]["standing_unit"]

class Region:
    '''
    Creates an object that handles in-game regions, as defined in "map/region.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/region.txt")
        self.regions = {}
        self.areas = {}

        with open(self.path, encoding="ansi") as fp:
            content = re.sub("#.*", "", fp.read())

            for match in re.finditer(r'(\w+)\s*=\s*{\s*(?:monsoon\s*=\s*{[^{}]*}\s*){0,}\s*areas\s*=\s*{([^{}]*?)}\s*(?:monsoon\s*=\s*{[^{}]*}\s*){0,}\s*}',
                                     content):
                region = match.group(1) # Region name
                areas = list(match.group(2).strip().split()) # List of area names

                self.regions[region] = areas

                for area in areas:
                    if area not in self.areas:
                        self.areas[area] = region

    def get_region(self, area):
        '''Returns region containing the given area.'''
        return self.areas.get(area)

class Terrain:
    '''
    Creates an object that handles in-game terrain, as defined in "map/terrain.txt".
    '''
    def __init__(self, game_directory):
        self.path = game_directory.get_path("map/terrain.txt")
        self.terrains = {}
        self.provinces = {}

        ps = ParadoxScript(self.path)

        for terrain in ps.get_keys("categories"):
            color = ps.get_value("categories", terrain, "color")
            color = color[0] if color and isinstance(color[0], list) else color

            self.terrains[terrain] = {
                "color": tuple(color),
                "provinces": ps.get_value("categories", terrain, "terrain_override")
            }

            for province_id in self.terrains[terrain]["provinces"]:
                self.provinces[province_id] = terrain or None

    def has_terrain_override(self, province_id):
        '''Returns true if given province has a terrain override.'''
        return province_id in self.provinces

    def get_terrain(self, province_id):
        '''Returns terrain of given province.'''
        return self.provinces.get(province_id)

    def get_color(self, province_id):
        '''Returns color of given province's terrain type.'''
        if not self.has_terrain_override(province_id):
            return None

        return self.terrains[self.get_terrain(province_id)]["color"]
