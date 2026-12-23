'''
Module that handles history of provinces, countries, subject relationships, etc.
'''

import os
import hashlib
import json
import re

from functools import lru_cache
from common import Buildings, Governments
from paradoxscript_to_json import ParadoxScript
from date import Date
from decorators import print_time

CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")

def get_hash(string):
    '''
    Returns the hash value of a given string.
    '''
    return hashlib.sha256(bytes(string, encoding="utf-8")).hexdigest()

class History:
    '''
    Class that reads and handles history of both provinces and countries.
    '''
    @print_time
    def __init__(self, game_directory, history_type="provinces"):
        entries = {}
        has_changed = False

        # These are sometimes needed here:
        self.buildings = Buildings(game_directory)
        self.governments = Governments(game_directory)

        # Reverse order of searched directories:
        directory_list = list(game_directory.paths(f"history/{history_type}"))
        directory_list.reverse()

        # Cache-file stuff:
        if not os.path.isdir(CACHE_PATH):
            os.mkdir(CACHE_PATH)

        cache_file_path = os.path.join(
            CACHE_PATH, f"{history_type}_history_{get_hash(' '.join(directory_list))}.json"
        )

        if os.path.isfile(cache_file_path):
            with open(cache_file_path, encoding="ansi") as fp:
                content = fp.read()

                if len(content) != 0:
                    entries = json.loads(content)

        # Gather province/country information:
        for directory in directory_list:
            for file in os.listdir(directory):
                file_path = os.path.join(directory, file)

                # Find province ID/country tag in filename:
                try:
                    entry = re.search(r'(\w+)(?:\s*-\s*(.*)){0,1}\.txt', file).group(1)
                except AttributeError:
                    continue # (No group found)

                # Try opening the file using both UTF-8 and ANSI:
                try:
                    with open(file_path, encoding="utf-8") as fp:
                        file_hash = get_hash(fp.read())
                except UnicodeDecodeError:
                    with open(file_path, encoding="ansi") as fp:
                        file_hash = get_hash(fp.read())

                # Skip file if hash value is unchanged:
                try:
                    if entries[entry][file]["hash"] == file_hash:
                        continue
                except KeyError:
                    pass

                # Add province ID/country tag, filename and hash to 'entries':
                if entry not in entries:
                    entries[entry] = {}

                if file not in entries[entry]:
                    entries[entry][file] = {
                        "hash": None,
                        "main": []
                    }

                if entries[entry][file]["hash"] != file_hash:
                    entries[entry][file]["hash"] = file_hash
                    has_changed = True

                # Store file information:
                ps = ParadoxScript(file_path)
                entries[entry][file]["main"] = ps.paradoxscript

        # Cache entries:
        if has_changed:
            with open(cache_file_path, "w", encoding="ansi") as fp:
                json.dump(entries, fp, ensure_ascii=False, indent=4)

        self.entries = {}

        for entry in entries.keys():
            for file in entries[entry].keys():
                ps = ParadoxScript(elements=entries[entry][file]["main"])

                try:
                    self.entries[entry].paradoxscript += ps.paradoxscript
                except KeyError:
                    self.entries[entry] = ps

    def __contains__(self, key):
        if isinstance(key, int):
            key = str(key) # Province ID's are stored as strings in dict

        return key in self.entries

    @lru_cache(maxsize=255)
    def get_value(self, key, date, attribute, include_date=False):
        '''
        Takes a key (tag/province ID), date and attribute.
        Returns the associated value (and optionally date).
        '''
        # Type checking:
        if not isinstance(key, (str, int)):
            raise TypeError("'key' must be a string or an int")

        if not isinstance(date, (str, Date)):
            raise TypeError("'date' must be a string or a Date")

        if not isinstance(attribute, str):
            raise TypeError("'attribute' must be a string")

        # Value checking:
        if isinstance(key, int):
            key = str(key)

        if key not in self.entries:
            raise ValueError(f"key not found: '{key}'")

        if isinstance(date, Date):
            date = str(date)

        if isinstance(date, str) and not Date(date):
            raise ValueError(f"invalid date: '{date}'")

        ps = self.entries[key]
        values = []
        last_change_date = [None]

        # Return dict of government and reforms:
        if attribute in ("add_government_reform",
                         "remove_government_reform",
                         "government_reforms"):
            values = { "government": None }
        # Return dict of forts:
        elif attribute == "forts":
            fort_buildings = self.buildings.get_forts()

            has_forts = {fort: False for fort in fort_buildings}

        for date, entries in ps.dated("1.1.1", date):
            # Add or remove value from values, if key is "add" or "remove":
            def add_or_remove(add, remove):
                for key, value in entries:
                    if key == add and value not in values:
                        values.append(value)
                        last_change_date[0] = date
                    elif key == remove and value in values:
                        values.remove(value)
                        last_change_date[0] = date

            # Cores:
            if attribute in ("add_core",
                             "remove_core",
                             "cores"):
                add_or_remove("add_core", "remove_core")
            # Claims:
            elif attribute in ("add_claim",
                               "remove_claim",
                               "claims"):
                add_or_remove("add_claim", "remove_claim")
            # Permanent claims:
            elif attribute in ("add_permanent_claim",
                               "remove_permanent_claim",
                               "permanent_claims"):
                add_or_remove("add_permanent_claim", "remove_permanent_claim")
            # Accepted cultures:
            elif attribute in ("add_accepted_culture",
                               "remove_accepted_culture",
                               "accepted_cultures"):
                add_or_remove("add_accepted_culture", "remove_accepted_culture")
            # Country flags:
            elif attribute in ("set_country_flag",
                               "clr_country_flag",
                               "country_flags"):
                add_or_remove("set_country_flag", "clr_country_flag")
            # Province flags:
            elif attribute in ("set_province_flag",
                               "clr_province_flag",
                               "province_flags"):
                add_or_remove("set_province_flag", "clr_province_flag")
            # Discoveries:
            elif attribute == "discovered_by":
                add_or_remove("discovered_by", "_")
            # Government reforms:
            elif attribute in ("add_government_reform",
                               "remove_government_reform",
                               "government_reforms"):
                current_government = entries.get_value("government")

                if current_government and current_government != values.get("government"):
                    values = { "government": current_government }
                    last_change_date[0] = date

                current_value = entries.get_value("add_government_reform")

                if current_value and not isinstance(current_value, list):
                    current_value = [current_value]

                if current_value and values.get("government") in self.governments:
                    government_reforms = self.governments[values.get("government")]

                    for reform_tier, reforms in government_reforms.items():
                        for current_reform in current_value:
                            if current_reform in reforms:
                                values[reform_tier] = current_reform
                                last_change_date[0] = date
            # Forts:
            elif attribute == "forts":
                for fort in fort_buildings:
                    current_value = entries.get_value(fort)

                    if current_value in (True, False):
                        has_forts[fort] = current_value
                        last_change_date[0] = date
            # Discoveries (by specified group):
            elif attribute.startswith("discovered_by_"):
                target_group = re.search("discovered_by_(.*)", attribute).group(1)

                for key, value in entries:
                    if key == "discovered_by" and value == target_group and date not in values:
                        values.append(date)
                        last_change_date[0] = date
            else:
                current_value = entries.get_value(attribute)

                if current_value:
                    if isinstance(current_value, list):
                        current_value = current_value[-1] # We only care about the latest entry

                    values = current_value
                    last_change_date[0] = date

        # Return fort level:
        if attribute == "forts":
            values = 0

            for fort, value in has_forts.items():
                if value is True:
                    values += fort_buildings[fort] # Add fort level

            values = str(values)
        # Return discoveries, excluding tags:
        elif attribute == "discovered_by":
            values.sort()

            for value in values.copy():
                if re.search(r"^\w{3}$", value):
                    values.remove(value)
        # Return only date of first discovery:
        elif attribute.startswith("discovered_by_"):
            if len(values) > 1:
                values = values[:1]

        # Return singleton-like values:
        if not values or values in ("---", "XXX"):
            values = None

        if include_date:
            return values, last_change_date[0]

        return values

class Subjects:
    '''
    Class for handling subject relationships found in "history/diplomacy/".
    '''
    def __init__(self, game_directory):
        self.subjects = []
        files = {}

        for directory in game_directory.paths("history/diplomacy"):
            for file in os.listdir(directory):
                if file not in files:
                    files[file] = directory

        for file, directory in files.items():
            file_path = os.path.join(directory, file)

            with open(file_path, encoding="ansi") as fp:
                content = re.sub("#.*", "", fp.read())
                pattern = r"(\w+)\s*=\s*{([\S\s]*?)}"

                matches = ([match[1], match[2]] for match in re.finditer(pattern, content))

            for match in matches:
                subject = {}

                try:
                    match[1] = match[1].replace("\t", " ")
                    match[1] = match[1].replace("  ", " ")
                    match[1] = match[1].replace('"', "")
                    match[1] = match[1].replace(" =", "=")
                    match[1] = match[1].replace("= ", "=")

                    if match[0] != "dependency":
                        subject["relation"] = match[0]

                        if match[0] in ("vassal", "march"):
                            subject["subject_type"] = match[0]
                        elif match[0] == "union":
                            subject["subject_type"] = "personal_union"
                        else:
                            subject["subject_type"] = None
                    else:
                        subject["relation"] = re.search(r"(?<=subject_type=)[^#\s]+",
                                                        match[1]).group(0)
                        subject["subject_type"] = re.search(r"(?<=subject_type=)[^#\s]+",
                                                            match[1]).group(0)

                    subject["first"] = re.search(r"(?<=first=)[^#\s]+", match[1]).group(0)
                    subject["second"] = re.search(r"(?<=second=)[^#\s]+", match[1]).group(0)
                    subject["start_date"] = re.search(r"(?<=start_date=)[^#\s]+", match[1]).group(0)
                    subject["end_date"] = re.search(r"(?<=end_date=)[^#\s]+", match[1]).group(0)

                    self.subjects.append(subject)
                except AttributeError:
                    pass

    def get_overlord(self, tag, date):
        '''
        Returns overlord's tag of given tag during the given date. If not a subject, returns 'None'.
        '''
        date = re.search(r"(\d*)\.(\d*)\.(\d*)", date)
        date = date[1].zfill(4) + date[2].zfill(2) + date[3].zfill(2)

        for subject in (sub for sub in self.subjects
                        if sub["second"] == tag and sub["subject_type"]):
            start_date = re.search(r"(\d*)\.(\d*)\.(\d*)", subject["start_date"])
            start_date = start_date[1].zfill(4) + start_date[2].zfill(2) + start_date[3].zfill(2)

            end_date = re.search(r"(\d*)\.(\d*)\.(\d*)", subject["end_date"])
            end_date = end_date[1].zfill(4) + end_date[2].zfill(2) + end_date[3].zfill(2)

            if start_date <= date < end_date:
                return subject

        return None

    def get_all_subjects(self, date):
        '''
        Returns a list of all subjects present during the given date.
        '''
        subjects = []
        date = re.search(r"(\d*)\.(\d*)\.(\d*)", date)
        date = date[1].zfill(4) + date[2].zfill(2) + date[3].zfill(2)

        for subject in (sub for sub in self.subjects if sub["subject_type"]):
            start_date = re.search(r"(\d*)\.(\d*)\.(\d*)", subject["start_date"])
            start_date = start_date[1].zfill(4) + start_date[2].zfill(2) + start_date[3].zfill(2)

            end_date = re.search(r"(\d*)\.(\d*)\.(\d*)", subject["end_date"])
            end_date = end_date[1].zfill(4) + end_date[2].zfill(2) + end_date[3].zfill(2)

            if start_date <= date < end_date:
                subjects.append(subject)

        return subjects
