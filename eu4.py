'''
Module that collects various classes into one manager class.
'''

from common import Buildings, Countries, Cultures, Governments, ProvinceNames, Religions
from date import Date
from decorators import print_time
from game_directory import GameDir
from history import History, Subjects
from localisation import Localisation
from map import Adjacencies, Area, Climate, Continent, Default, Definition, Positions, Region, \
                Terrain

class EU4:
    '''
    Stores subclasses containing game information, gathered
    using the given 'game_directory' and 'date' parameters.
    '''
    @print_time
    def __init__(self, game_directory, date):
        if not isinstance(game_directory, GameDir):
            raise TypeError("'game_directory' must be a GameDir")

        if not isinstance(date, (str, Date)):
            raise TypeError("'date' must be a string or a Date")

        self.game_directory = game_directory
        self.date = date

        if isinstance(date, str):
            self.date = Date(date)

        self.buildings = Buildings(game_directory)
        self.country_def = Countries(game_directory)
        self.cultures = Cultures(game_directory)
        self.governments = Governments(game_directory)
        self.province_names = ProvinceNames(game_directory)
        self.religions = Religions(game_directory)
        self.countries_history = History(game_directory, history_type="countries")
        self.provinces_history = History(game_directory, history_type="provinces")
        self.localisation = Localisation(game_directory)
        self.adjacencies = Adjacencies(game_directory)
        self.areas = Area(game_directory)
        self.climate = Climate(game_directory)
        self.continents = Continent(game_directory)
        self.default = Default(game_directory)
        self.definition = Definition(game_directory)
        self.positions = Positions(game_directory)
        self.regions = Region(game_directory)
        self.terrains = Terrain(game_directory)
        self.subjects = Subjects(game_directory)

        self.country_dict = {}
        self.province_dict = {}
        self.religion_dict = {}
        self.culture_dict = {}

        # Add each country to dictionary:
        for tag in self.country_def.keys():
            self.country(tag)

        # Add each province to dictionary:
        for province_id in self.definition.province_id_to_color:
            self.province(province_id)

    # ================
    # COUNTRY METHODS:
    # ================
    def country(self, tag):
        '''
        Returns 'Country' object of the desired tag.
        
        Invalid tag's provided will return a dummy 'Country' with tag == "".
        '''
        # Check if the tag is valid:
        if tag not in self.country_def:
            tag = ""

        # Create new 'Country' instance:
        if isinstance(tag, str) and tag not in self.country_dict:
            self.country_dict[tag] = Country(tag, self.date, self)

        return self.country_dict[tag]

    def countries(self):
        '''
        Returns an iterator of 'Country' objects.
        '''
        return (country for country in self.country_dict.values() if country.tag != "")

    def existing_countries(self):
        '''
        Returns an iterator of 'Country' objects that exist on the map during the historical date.
        '''
        return (country for country in self.country_dict.values() if country.exists())

    # =================
    # PROVINCE METHODS:
    # =================
    def province(self, province_id):
        '''
        Returns 'Province' object of the desired province ID.
        
        Invalid province_id's provided will return a dummy 'Province' with ID == 0.
        '''
        # Convert value to int if it is a color tuple:
        if isinstance(province_id, tuple) and province_id != ():
            province_id = self.definition.get_province_id(province_id)

        # Convert value to int if it is a numeric string:
        if isinstance(province_id, str) and province_id.isnumeric():
            province_id = int(province_id)

        # Check if the province ID is valid:
        if province_id not in self.definition.province_id_to_color:
            province_id = 0

        # Create new 'Province' instance:
        if isinstance(province_id, int) and province_id not in self.province_dict:
            self.province_dict[province_id] = Province(province_id, self.date, self)

        return self.province_dict[province_id]

    def provinces(self):
        '''
        Returns an iterator of 'Province' objects.
        '''
        return (province for province in self.province_dict.values() if province.province_id != 0)

    # =================
    # RELIGION METHODS:
    # =================
    def religion(self, key):
        '''
        Returns 'Religion' object of the desired key.
        
        Invalid keys provided will return a dummy 'Religion' with key == "".
        '''
        # Check if the key is valid:
        if key not in self.religions:
            key = ""

        # Create new 'Religion' instance:
        if isinstance(key, str) and key not in self.religion_dict:
            self.religion_dict[key] = Religion(key, self)

        return self.religion_dict[key]

    # ================
    # CULTURE METHODS:
    # ================
    def culture(self, key):
        '''
        Returns 'Culture' object of the desired key.
        
        Invalid keys provided will return a dummy 'Culture' with key == "".
        '''
        # Check if the key is valid:
        if key not in self.cultures:
            key = ""

        # Create new 'Culture' instance:
        if isinstance(key, str) and key not in self.culture_dict:
            self.culture_dict[key] = Culture(key, self)

        return self.culture_dict[key]

class Country:
    '''
    Creates a Country object containing information about the country.
    '''
    def __init__(self, tag, date, eu4):
        self.attributes = {
            "tag": tag,
            "provinces": [],
            "subjects": []
        }
        self.date = date
        self.eu4 = eu4

    def __repr__(self):
        return str(self.attributes)

    def __bool__(self):
        return self.tag != ""

    def __eq__(self, other):
        if isinstance(other, Country):
            return self.tag == other.tag

        if isinstance(other, str):
            return self.tag == other

        return False

    def __getattr__(self, attribute):
        if attribute == "attributes":
            return self.attributes

        if attribute in self.attributes:
            return self.attributes[attribute]

        ## Handle requested attributes:
        if attribute == "color":
            self.attributes[attribute] = self.eu4.country_def[self.tag]["color"]

        elif attribute in ("overlord", "subject_type"):
            subject_relationship = self.eu4.subjects.get_overlord(self.tag, str(self.date))

            if attribute == "overlord":
                if subject_relationship:
                    overlord = self.eu4.country(subject_relationship["first"])
                    overlord.subjects.append(self)

                    self.attributes[attribute] = overlord
                else:
                    self.attributes[attribute] = self.eu4.country(None)
            else:
                self.attributes[attribute] = subject_relationship["subject_type"] \
                                             if subject_relationship else None

        elif attribute == "name":
            self.attributes[attribute] = self.eu4.localisation[self.tag]

        else:
            value = None

            # Look for data from attribute in history:
            if self.tag in self.eu4.countries_history:
                value = self.eu4.countries_history.get_value(self.tag, str(self.date), attribute)

            # Turn certain strings into special objects:
            if attribute in ("capital", "fixed_capital"):
                value = self.eu4.province(value)

            elif attribute in ("religion", "secondary_religion"):
                value = self.eu4.religion(value)

            elif attribute == "primary_culture":
                value = self.eu4.culture(value)

            self.attributes[attribute] = value

        return self.attributes[attribute]

    # ========
    # METHODS:
    # ========
    def exists(self):
        '''
        Returns 'True' if the country exists on the map, i.e. owns at least one province
        '''
        if self.tag != "" and len(self.provinces) != 0:
            return True

        return False

class Province:
    '''
    Creates a Province object containing information about the province.
    '''
    def __init__(self, province_id, date, eu4):
        self.attributes = { "province_id": province_id }
        self.date = date
        self.eu4 = eu4

    def __repr__(self):
        return str(self.attributes)

    def __bool__(self):
        return self.province_id != 0

    def __eq__(self, other):
        if isinstance(other, Province):
            return self.province_id == other.province_id

        if isinstance(other, str):
            return self.province_id == other

        return False

    def __getattr__(self, attribute):
        if attribute == "attributes":
            return self.attributes

        if attribute in self.attributes:
            return self.attributes[attribute]

        ## Handle requested attributes:
        if attribute == "color":
            self.attributes[attribute] = self.eu4.definition.get_color(self.province_id)

        elif attribute == "area":
            self.attributes[attribute] = self.eu4.areas.get_area(self.province_id)

        elif attribute == "region":
            self.attributes[attribute] = self.eu4.regions.get_region(self.area)

        elif attribute == "terrain":
            self.attributes[attribute] = self.eu4.terrains.get_terrain(self.province_id)

        elif attribute == "names":
            self.attributes[attribute] = self.eu4.province_names.get(self.province_id, {})

        elif attribute == "name":
            tag = self.owner.tag
            primary_culture = self.owner.primary_culture.name
            culture_group = self.owner.primary_culture.culture_group

            self.attributes[attribute] = self.names.get(tag) or self.names.get(primary_culture) or \
                                         self.names.get(culture_group) or \
                                         self.eu4.localisation.get(f"PROV{self.province_id}")

            if isinstance(self.attributes[attribute], tuple):
                self.attributes[attribute] = self.attributes[attribute][0]

        elif attribute == "center":
            center = self.eu4.positions.get_center(self.province_id)
            # Different reference points:
            center = (center[0], self.eu4.default.height - center[1]) \
                     if len(center) == 2 \
                     else (0, 0)

            self.attributes[attribute] = center

        elif attribute == "development":
            adm = self.base_tax or 0
            dip = self.base_production or 0
            mil = self.base_manpower or 0

            self.attributes[attribute] = int(adm) + int(dip) + int(mil)

        else:
            value = None

            # Look for data from attribute in history:
            if self.province_id in self.eu4.provinces_history:
                value = self.eu4.provinces_history.get_value(self.province_id,
                                                             str(self.date),
                                                             attribute)

            # Turn certain strings into special objects:
            if attribute in ("owner", "controller", "tribal_owner"):
                value = self.eu4.country(value)

                if attribute == "owner":
                    value.provinces.append(self)

            elif attribute == "cores":
                value = value or []
                value = [self.eu4.country(attr) for attr in value]

            elif attribute == "religion":
                value = self.eu4.religion(value)

            elif attribute == "culture":
                value = self.eu4.culture(value)

            self.attributes[attribute] = value

        return self.attributes[attribute]

    # ========
    # METHODS:
    # ========
    def is_impassable(self):
        '''
        Returns 'True' if province is an impassable desert/mountain province.
        '''
        return self.eu4.climate.get_climate(self.province_id) == "impassable"

    def is_sea(self):
        '''
        Returns 'True' if province is a sea navigable by ships.
        '''
        return self.province_id in self.eu4.default.sea_starts

    def is_lake(self):
        '''
        Returns 'True' if province is a lake (not navigable by ships).
        '''
        return self.province_id in self.eu4.default.lakes

    def get_name_if(self, tag=None, primary_culture=None, culture_group=None):
        '''
        Returns name of the province under given circumstances.
        '''
        name = ""

        if tag is not None:
            country = self.eu4.country(tag)
            primary_culture = country.primary_culture.name
            culture_group = country.primary_culture.culture_group

            name = self.names.get(tag) or self.names.get(primary_culture) or \
                   self.names.get(culture_group) or ""

        elif primary_culture is not None:
            primary_culture = self.eu4.culture(primary_culture).name
            culture_group = self.eu4.culture(primary_culture).culture_group

            name = self.names.get(primary_culture) or self.names.get(culture_group) or ""

        elif culture_group is not None:
            name = self.names.get(culture_group, "")

        if isinstance(name, tuple):
            name = name[0]

        return name

class Religion:
    '''
    Creates a Religion object containing information about the religion.
    '''
    def __init__(self, key, eu4):
        self.name = key
        self.color = eu4.religions.get(key)

    def __repr__(self):
        return self.name

    def __bool__(self):
        return self.name != ""

    def __eq__(self, other):
        if isinstance(other, Religion):
            return self.name == other.name

        if isinstance(other, str):
            return self.name == other

        return False

class Culture:
    '''
    Creates a Culture object containing information about the culture.
    '''
    def __init__(self, key, eu4):
        self.name = key

        value = eu4.cultures.get(key, {})

        self.culture_group = value.get("culture_group")
        self.primary = eu4.country(value.get("primary"))

    def __repr__(self):
        return self.name

    def __bool__(self):
        return self.name != ""

    def __eq__(self, other):
        if isinstance(other, Culture):
            return self.name == other.name

        if isinstance(other, str):
            return self.name == other

        return False
