'''
Module handles turning paradox script files into a readable JSON-format.
'''

import re
import json
import os

from date import Date

ERROR_LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
open(ERROR_LOG_PATH, "w", encoding="ansi").close() # Create empty file

def convert_paradoxscript_to_json(string, is_history_file=False):
    '''
    Converts characters within a typical Paradoxscript file to make it a JSON-serializable format.
    
    NOT PERFECT! Certain edge cases have not been accounted for.
    Also, case sensitive. TODO: FIX THAT, IDIOT.
    '''
    def ruler_roman_numeral(match):
        numerals = {
            "#0": "0",
            "#1": "I",
            "#2": "II",
            "#3": "III",
            "#4": "IV",
            "#5": "V",
            "#6": "VI",
            "#7": "VII",
            "#8": "VIII",
            "#9": "IX",
            "#10": "X",
        }

        return match.group().replace(match.group(1), numerals[match.group(1)])

    def values_in_quotes(match):
        return_list = []

        for word in re.finditer(r'("[^"]+"|\w+)', match.group(2)):
            word = word.group()
            word = re.sub('"', r'\"', word)
            word = re.sub(r'\s{2,}', ' ', word)
            return_list.append(f'"{word}"')

        return return_list

    # Change roman numerals in ruler names (e.g. "#1")
    string = re.sub(r'name\s*=\s*"[^"]*(#\d+)[^"]*"', ruler_roman_numeral, string)
    string = re.sub(r'("[^"\n]*)\s+#\d+([^"\n]*")', lambda x: x.group(1) + x.group(2), string)

    # Remove comments
    string = re.sub('#.*', '', string)

    string = re.sub('{', '[', string)
    string = re.sub('}', '] }', string)
    string = re.sub('"', '\"', string)

    string = '[\n' + string + '\n]'

    # This gave me a headache... don't ask me how it works, I forgot
    string = re.sub(r'(\w+)\s*=\s*\[([^=]*?)\]', # e.g. reforms
                    lambda x: f'{x.group(1)} = [ ' + ', '.join(values_in_quotes(x)) + ' ]',
                    string)
    string = re.sub(r'([\w\.:]+)\s*=\s*(?<!\\)\[', # e.g. dates
                    lambda x: '{ ' + f'"{x.group(1)}": [',
                    string)
    string = re.sub(r'("[^"]+"|[\w\.:]+)\s*=\s*([^\s"(?<!\\)\[(?<!\\)\]]+)', # e.g. attributes
                    lambda x: '{ ' + f'"{x.group(1)}": "{x.group(2)}"' + ' }',
                    string)
    string = re.sub(r'([\w\.:]+)\s*=\s*"(.*?)"', # e.g. cities
                    lambda x: '{ ' + f'"{x.group(1)}": "\\"{x.group(2)}\\""' + ' }',
                    string)

    # Separators
    string = re.sub(r'(?<!\\)"\s*"', '","', string)
    string = re.sub(r'(?<!\\)"\s*{', '",{', string)
    string = re.sub(r'(?<!\\)}\s*"', '},"', string)
    string = re.sub(r'(?<!\\)}\s*{', '},{', string)

    # Close any un-closed brackets
    while string.count("{") > string.count("}"):
        string += "}"
    while string.count("{") < string.count("}"):
        string = "{" + string

    # These break it, so 'Laaazy solution' time
    string = re.sub(r'(?<=\s)"monarch_names": \[([\s\S]*?)\]', '"monarch_names": []', string)

    # Update potential non-string values
    string = re.sub('"yes"', 'true', string)
    string = re.sub('"no"', 'false', string)
    string = re.sub(r'"(-{0,1}\d+)"', lambda x: x.group(1), string) # ints
    string = re.sub(r'"(-{0,1}\d+\.\d+)"', lambda x: x.group(1), string) # floats

    # Try loading the final string
    try:
        json_elements = json.loads(string)
    except json.decoder.JSONDecodeError as e:
        json_elements = []

        with open(ERROR_LOG_PATH, "a", encoding="ansi") as fp:
            fp.write(f'{e}:\n{string}\n')

    if is_history_file:
        # All entries outside a date block are considered "1.1.1" (technically "2.1.1" in-game)
        undated = { "1.1.1": [] }

        for dictionary in json_elements.copy():
            key = list(dictionary.keys())[0]

            if not re.search(r"\d+\.\d+\.\d+", key):
                undated["1.1.1"].append(dictionary.copy())
                json_elements.remove(dictionary)

        if undated["1.1.1"]:
            json_elements = [undated] + json_elements

    return json_elements

class ParadoxScript:
    '''
    Creates an object that handles data found in paradoxscript files.
    '''
    def __init__(self, file_path="", elements=None, is_history_file=False):
        # If provided a file path:
        if os.path.isfile(file_path):
            with open(file_path, encoding="ansi") as fp:
                text = fp.read()

            # Lazy solution:
            if "history" in file_path and any(e in file_path for e in ("countries", "provinces")):
                is_history_file = True

            self.paradoxscript = convert_paradoxscript_to_json(text, is_history_file)
        # If provided a list of elements:
        elif elements is not None:
            if not isinstance(elements, list):
                raise TypeError("'elements' must be a list")

            self.paradoxscript = elements
        else:
            raise FileNotFoundError(f"invalid path: {file_path!r}")

    def get_value(self, *args):
        '''
        Method that returns a value associated with a particular keyword.
        '''
        def _handler(item_list, keyword):
            return_list = []

            for item in item_list:
                if not isinstance(item, dict):
                    return []

                key, value = list(item.items())[0]

                if key == keyword:
                    return_list.append(value)

            if len(return_list) == 1:
                return return_list[0]

            return return_list

        value = self.paradoxscript

        for item in args:
            if not isinstance(value, list):
                break

            value = _handler(value, item)

        return value

    def get_keys(self, *args):
        '''
        Method that returns a list of possible keys.
        '''
        item_list = self.get_value(*args)
        key_list = []

        if item_list:
            for item in item_list:
                key = list(item.keys())[0]
                key_list.append(key)

        return key_list

    def __repr__(self):
        return str(self.paradoxscript)

    def __iter__(self):
        for item in self.paradoxscript:
            key, value = list(item.items())[0]

            if isinstance(value, list):
                value = ParadoxScript(elements=value)

            yield key, value

    def dated(self, min_date=None, max_date=None):
        '''
        Iterate over entries in a history file. Returns tuple of date and entry for each iteration.
        Optional parameters decide date range, ex. min_date="1444.11.11", max_date="1821.1.1"
        '''
        for item in sorted(self.paradoxscript, key=lambda x: Date(list(x.keys())[0])):
            date, entry = list(item.items())[0]

            if min_date and Date(date) < Date(min_date):
                continue

            if max_date and Date(date) > Date(max_date):
                break

            if isinstance(entry, list):
                entry = ParadoxScript(elements=entry)

            yield date, entry

def _test_paradoxscript_to_json():
    for dirpath, _, filenames in os.walk(os.path.join(os.environ["EU4_PATH"], "common")):
        for filename in filenames:
            if ".txt" in filename and "graphicalculturetype.txt" not in filename:
                file_path = os.path.join(dirpath, filename)

                try:
                    ParadoxScript(file_path)
                except Exception as e: # pylint: disable=broad-exception-caught
                    print(file_path)
                    print(e)

if __name__ == "__main__":
    _test_paradoxscript_to_json()
