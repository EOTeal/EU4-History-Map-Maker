'''
Main module for EU4-History-Map-Maker. "make_map" function is used to generate maps.
'''

import os
import hashlib
import math
import re
import colorsys

from PIL import Image, ImageDraw, ImageFont
from decorators import print_time
from eu4 import EU4
from game_directory import GameDir
from logger import log_this

class ImageMap:
    '''
    Class that creates a PIL Image object with expanded methods for creating maps.
    '''
    def __init__(self, *args, **kwargs):
        self.open(*args, **kwargs)

    def __getattr__(self, key):
        if key == "_img":
            raise AttributeError("invalid ImageMap attribute")

        if key not in '''open
                         getcolors
                         fillprimarycolor
                         fillstripedcolor
                         paste
                         text
                         multitext
                         line
                         legend
                         save'''.split():
            return getattr(self._img, key)

        return getattr(self, key)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        del self

    @print_time
    def open(self, filename, crop=None, scale=1):
        '''
        Opens a map image file for map-making, "map/provinces.bmp" for example.
        '''
        self._img = Image.open(filename).convert("RGB")
        self.crop_value = crop
        self.scale = scale

        if crop:
            self._img = self._img.crop(crop)

        width, height = self.width, self.height # Doing this once here is faster, for some reason

        # Color-based pointers are created here:
        self.pixel_data = self.load()
        self.pixel_list = [-1] * (width * height)
        self.color_pointers_primary = {}
        self.color_pointers_striped = {}
        self.color_bordering_pixels = {}
        self.color_contained_pixels = {}

        for color in self.getcolors():
            self.color_pointers_primary[color] = list(color)
            self.color_pointers_striped[color] = list(color)
            self.color_bordering_pixels[color] = {}
            self.color_contained_pixels[color] = []

        for i, color in enumerate(self.getdata()):
            x = i % width
            y = i // width

            # Add pointers for primary/striped color pixels:
            if (x + y) % 7 < 5:
                self.pixel_list[i] = self.color_pointers_primary[color]
            else:
                self.pixel_list[i] = self.color_pointers_striped[color]

            try:
                left_color = self.pixel_data[x - 1, y]
            except IndexError:
                left_color = None

            try:
                abve_color = self.pixel_data[x, y - 1]
            except IndexError:
                abve_color = None

            # Add pointers for border pixels:
            if left_color and left_color != color:
                self.color_bordering_pixels[left_color].setdefault(color, list(left_color))
                self.color_bordering_pixels[color].setdefault(left_color, list(color))

                self.pixel_list[i - 1] = self.color_bordering_pixels[left_color][color]
                self.pixel_list[i] = self.color_bordering_pixels[color][left_color]

            if abve_color and abve_color != color:
                self.color_bordering_pixels[abve_color].setdefault(color, list(abve_color))
                self.color_bordering_pixels[color].setdefault(abve_color, list(color))

                self.pixel_list[i - width] = self.color_bordering_pixels[abve_color][color]
                self.pixel_list[i] = self.color_bordering_pixels[color][abve_color]

            # Note which pixel coordinates belong to which color:
            self.color_contained_pixels[color].append((x, y))

        # Init. layers:
        self.blank_image = Image.new("RGBA", (width * scale, height * scale), (255, 255, 255, 0))
        self.river_layer = self.blank_image.copy()
        self.other_layer = self.blank_image.copy()
        self.image_layer = self.blank_image.copy()

        self.draw = ImageDraw.Draw(self.other_layer)

        return self

    def getcolors(self):
        '''
        Returns a list of all colors within the original map image.
        '''
        return [x[1] for x in self._img.getcolors(maxcolors=256*256)]

    def fillprimarycolor(self, old_color, new_color):
        '''
        Replaces main "old_color" with "new_color" on the map.
        '''
        if old_color in self.color_pointers_primary:
            self.color_pointers_primary[old_color][:3] = new_color[:3]

        return self

    def fillstripedcolor(self, old_color, new_color):
        '''
        Replaces secondary (striped) "old_color" with "new_color" on the map.
        '''
        if old_color in self.color_pointers_striped:
            self.color_pointers_striped[old_color][:3] = new_color[:3]

        return self

    def paste(self, xy, image_path="", image=None):
        '''
        Pastes another image onto the map in position "xy".
        '''
        if image_path:
            image = Image.open(image_path)

        if image:
            xy = (xy[0] * self.scale, xy[1] * self.scale) # Scale coordinates if necessary
            xy = xy[0] - image.width // 2, xy[1] - image.height // 2

            self.image_layer.paste(image, xy)

    def text(self,
             xy,
             text,
             fill=None,
             font=None,
             anchor=None,
             spacing=4,
             align='left',
             direction=None,
             features=None,
             language=None,
             stroke_width=0,
             stroke_fill=None,
             embedded_color=False):
        '''
        Add text onto the map in position "xy".
        '''
        xy = (xy[0] * self.scale, xy[1] * self.scale) # Scale coordinates if necessary

        self.draw.text(xy,
                       text,
                       fill,
                       font,
                       anchor,
                       spacing,
                       align,
                       direction,
                       features,
                       language,
                       stroke_width,
                       stroke_fill,
                       embedded_color)

    def multitext(self, color_group, text):
        '''
        Add text onto the map covering provinces with colors in "color_group".
        
        TODO Current name placement algorithm is VERY ugly,
        someone smarter (e.g. future me) please improve.
        '''
        if len(color_group) == 0:
            raise ValueError("'color_group' must not be empty.")

        pixels = []
        x_values = []
        y_values = []

        for color in color_group:
            if color in self.color_contained_pixels:
                pixels += self.color_contained_pixels[color]
                x_values += [pixel[0] for pixel in self.color_contained_pixels[color]]
                y_values += [pixel[1] for pixel in self.color_contained_pixels[color]]

        avg_x = sum(x_values) / len(pixels)
        avg_y = sum(y_values) / len(pixels)
        center = min(pixels, key=lambda pixel: abs(pixel[0] - avg_x) + abs(pixel[1] - avg_y))

        def linear_function(x, angle):
            angle_rad = math.radians(angle)

            slope = math.tan(angle_rad)
            y_intercept = center[1] - slope * center[0]

            y = slope * x + y_intercept

            return y

        best_angle, best_length = 0, 0

        for angle in range(0, 360, 5):
            length = 0

            for x in range(center[0], 0, -1):
                y = linear_function(x, angle)

                try:
                    if self.pixel_data[x, y] not in color_group:
                        break
                except IndexError:
                    break

                length += 1

            for x in range(center[0], self.width):
                y = linear_function(x, angle)

                try:
                    if self.pixel_data[x, y] not in color_group:
                        break
                except IndexError:
                    break

                length += 1

            if length > best_length:
                best_angle = angle
                best_length = length

        if best_angle > 90:
            best_angle -= 180

        text_image = Image.new("RGBA",
                               ((max(x_values) - min(x_values)) * self.scale,
                                (max(y_values) - min(y_values)) * self.scale),
                               (255, 255, 255, 0))
        text_image = text_image.rotate(best_angle)

        size = text_image.height // 5
        font = ImageFont.truetype("arial.ttf", size=size)

        while font.getlength(text) > text_image.width:
            try:
                size -= 0.5
                font = ImageFont.truetype("arial.ttf", size=size)
            except ValueError:
                break

        text_draw = ImageDraw.Draw(text_image)
        text_draw.text((text_image.width // 2, text_image.height // 2),
                       text,
                       fill=(0, 0, 0),
                       font=font,
                       anchor="mm")

        text_image = text_image.rotate(360 - best_angle)

        dest = (center[0] * self.scale - text_image.width // 2,
                center[1] * self.scale - text_image.height // 2)
        self.other_layer.alpha_composite(text_image, dest=dest)

    def line(self, xy, fill=None, width=0, joint=None):
        '''
        Pastes a line onto the map between positions "xy".
        '''
        xy = list(xy)

        for i, e in enumerate(xy):
            xy[i] = (e[0] * self.scale, e[1] * self.scale) # Scale coordinates if necessary

        self.draw.line(xy, fill, width, joint)

    def legend(self, entries, entry_size=128):
        '''
        Creates a color legend with definitions of colors on the map.
        '''
        legend_w = int(entry_size / 32 + entry_size * 4)
        legend_h = int(entry_size / 4 * int(len(entries) / 4 + 1))

        img = Image.new("RGBA", (legend_w, legend_h), (160, 160, 160, 255))
        drw = ImageDraw.Draw(img)
        drw.rectangle((0, 0, legend_w - 1, legend_h - 1), outline=(0, 0, 0))

        index_x = entry_size / 32
        index_y = entry_size / 32

        for color, text in entries.items():
            drw.rectangle((index_x, index_y, index_x + entry_size / 8, index_y + entry_size / 8),
                          fill=color)
            drw.text((index_x + entry_size / 8 + entry_size / 32, index_y + entry_size / 16),
                     text,
                     anchor="lm")

            index_x += entry_size

            if index_x >= img.width:
                index_x = entry_size / 32
                index_y += entry_size / 4

        if self.scale != 1:
            img.resize((img.width * self.scale, img.height * self.scale),
                       resample=Image.Resampling.NEAREST)

        self.paste(((img.width // 2) // self.scale, (img.height // 2) // self.scale), image=img)

    @print_time
    def save(self, filename):
        '''
        Saves the map as local file named "filename".
        '''
        pixels = map(tuple, self.pixel_list)
        pixels = list(pixels)

        _img = self._img.copy()
        _img.putdata(pixels)

        if self.scale != 1:
            _img = _img.resize((self.width * self.scale, self.height * self.scale),
                               resample=Image.Resampling.NEAREST)

        # Flatten the image by merging layers:
        _img = _img.convert("RGBA")

        _img.alpha_composite(self.river_layer)
        _img.alpha_composite(self.other_layer)
        _img.alpha_composite(self.image_layer)

        # Re-init. layers:
        self.river_layer = self.blank_image.copy()
        self.other_layer = self.blank_image.copy()
        self.image_layer = self.blank_image.copy()

        self.draw = ImageDraw.Draw(self.other_layer)

        # Finally, save as (slightly compressed 24-bit) image:
        _img = _img.convert("RGB")
        _img.save(filename)

        return _img

@print_time
def make_map(game_directory,
             image=None,
             crop=None,
             scale=1,
             filename="",
             date="1444.11.11",
             primary_color="owner",
             secondary_color="controller",
             border_color="overlord",
             text_attribute="",
             target_country=None,
             add_text_date=False,
             add_country_names=False,
             add_roads=False,
             add_rivers=False,
             add_legend=False):
    '''
    Creates a map with the given parameters.
    '''
    # Type checking:
    if not isinstance(game_directory, (GameDir, tuple, list)):
        raise TypeError("'game_directory' must be a GameDir, a tuple, or list")

    if not isinstance(image, (type(None), ImageMap)):
        raise TypeError("'image' must be an ImageMap")

    if not isinstance(crop, (type(None), tuple)):
        raise TypeError("'crop' must be None or a tuple")

    if not isinstance(scale, int):
        raise TypeError("'scale' must be an integer")

    if not isinstance(filename, str):
        raise TypeError("'filename' must be a string")

    if not isinstance(date, str):
        raise TypeError("'date' must be a string")

    if not isinstance(primary_color, str):
        raise TypeError("'primary_color' must be a string")

    if not isinstance(secondary_color, str):
        raise TypeError("'secondary_color' must be a string")

    if not isinstance(border_color, (type(None), str)):
        raise TypeError("'border_color' must be a None or a string")

    if not isinstance(text_attribute, (type(None), str, list)):
        raise TypeError("'text_attribute' must be None, a string, or list")

    if not isinstance(target_country, (type(None), str, list)):
        raise TypeError("'target_country' must be None, a string, or list")

    if not isinstance(add_text_date, bool):
        raise TypeError("'add_text_date' must be boolean")

    if not isinstance(add_country_names, bool):
        raise TypeError("'add_country_names' must be boolean")

    if not isinstance(add_roads, bool):
        raise TypeError("'add_roads' must be boolean")

    if not isinstance(add_rivers, bool):
        raise TypeError("'add_rivers' must be boolean")

    if not isinstance(add_legend, bool):
        raise TypeError("'add_legend' must be boolean")

    # Initialize variables:
    if not isinstance(game_directory, GameDir):
        game_directory = GameDir(game_directory)

    if image is None:
        image = ImageMap(game_directory.get_path("map/provinces.bmp"), crop=crop, scale=scale)

    if not secondary_color:
        secondary_color = primary_color

    eu4 = EU4(game_directory, date)
    width, height = image.width, image.height
    root_path = os.path.dirname(os.path.abspath(__file__))
    map_colors = {}

    # Helper functions:
    def is_included_country(country):
        '''
        Is the given tag relevant for this map? True/False.
        '''
        if isinstance(country, str):
            country = eu4.country(country)

        if not country: # 'False' if country equates to 'False'
            return False

        if not target_country: # No specified country(s)
            return True

        if country.tag == target_country or country.tag in list(target_country):
            return True

        if border_color == "overlord" and \
           (country.overlord.tag == target_country or
            country.overlord.tag in list(target_country)):
            return True

        return False

    def get_color_from_string(string):
        '''
        Returns a unqiue RGB color created from a given string.
        '''
        if not isinstance(string, str):
            string = str(string)

        hash_digest = hashlib.md5(string.encode()).hexdigest()
        r = int(hash_digest[0:2], 16)
        g = int(hash_digest[2:4], 16)
        b = int(hash_digest[4:6], 16)

        return (r, g, b)

    dev = {}

    def get_province_color(province, context):
        '''
        Returns new color of a province based on "context" (e.g. "owner", "controller", etc.).
        '''
        # If no province is found:
        if not province:
            return (122, 122, 122)

        # Is the province a sea, lake or wasteland?
        if province.is_sea():
            new_color = (43, 101, 236) # Sea
        elif province.is_lake():
            new_color = (43, 131, 236) # Lake
        else:
            new_color = (180, 180, 180) # Uncolonized/Wasteland

        # Color provinces according to their owner's color:
        if context == "owner":
            owner = province.owner

            if is_included_country(owner):
                new_color = owner.color
                map_colors[new_color] = owner.name

        # Color provinces according to their controller's color:
        elif context == "controller":
            controller = province.controller
            # tribal_owner = province.tribal_owner

            if is_included_country(controller):
                new_color = controller.color
                map_colors[new_color] = controller.name
            # elif is_included_country(tribal_owner):
            #     new_color = tribal_owner.color
            #     map_colors[new_color] = tribal_owner.name

        # Development (creates a heatmap):
        elif context == "development":
            if not dev:
                for col in image.getcolors():
                    dev[col] = eu4.province(col).development

            color_value = int((1 - (dev[province.color] / max(dev.values()))) * 255)
            new_color = (255, color_value, color_value)
            map_colors[new_color] = str(dev[province.color])

        # Areas:
        elif context == "area":
            new_color = eu4.areas.get_color(province.area) or get_color_from_string(province.area)
            map_colors[new_color] = eu4.localisation[province.area] or str(province.area)

        # Regions:
        elif context == "region":
            new_color = get_color_from_string(province.region)
            map_colors[new_color] = eu4.localisation[province.region] or str(province.region)

        # Cores:
        elif context == "cores":
            cores = province.cores

            if is_included_country(province.owner):
                if len(cores) == 1:
                    new_color = cores[0].color
                elif len(cores) > 1:
                    if province.owner in cores:
                        cores.remove(province.owner)

                    r = sum(country.color[0] for country in cores) // len(cores)
                    g = sum(country.color[1] for country in cores) // len(cores)
                    b = sum(country.color[2] for country in cores) // len(cores)

                    new_color = (r, g, b)

                map_colors[new_color] = ", ".join(c.tag for c in cores)

        # Governments:
        elif context == "government":
            owner = province.owner

            if is_included_country(owner):
                reforms = owner.government_reforms

                def sort_government_reforms(item):
                    if item[0] == "government":
                        return 0

                    government = reforms["government"]
                    government_reform_tiers = list(eu4.governments[government].keys())

                    return government_reform_tiers.index(item[0]) + 1

                reforms = dict(sorted(reforms.items(),
                               key=sort_government_reforms))

                # Remove boring ET reforms:
                for i in range(1, 11):
                    reforms.pop(f"early_reform_level_{i}", None)

                new_color = get_color_from_string(str(reforms))

                if new_color not in map_colors:
                    values = list(reforms.values())

                    # Custom government types:
                    if   (reforms.get('deliberative_assembly') == 'parliamentary_reform' and
                          reforms.get('absolute_rule_vs_constitutional') == 'regional_representation_reform' and
                          reforms.get('separation_of_power') == 'legislative_houses_reform' and
                          reforms.get('parliament_electorate_monarchy') == 'elected_parliament'):
                        # new_color = (247, 240, 87)
                        map_colors[new_color] = "Constitutional Monarchy"
                    elif (reforms.get('deliberative_assembly') == 'parliamentary_reform' and
                          reforms.get('absolute_rule_vs_constitutional') == 'regional_representation_reform' and
                          reforms.get('separation_of_power') == 'legislative_houses_reform' and
                          reforms.get('parliament_electorate_monarchy') == 'landed_parliament'):
                        # new_color = (174, 118, 163)
                        map_colors[new_color] = "Semi-const. Monarchy"
                    elif (reforms.get('deliberative_assembly') == 'parliamentary_reform' and
                          reforms.get('absolute_rule_vs_constitutional') == 'regional_representation_reform' and
                          reforms.get('separation_of_power') == 'legislative_houses_reform' and
                          reforms.get('parliament_electorate_monarchy') == 'appointed_parliament'):
                        # new_color = (136, 46, 255)
                        map_colors[new_color] = "Aristocratic Monarchy"
                    elif (reforms.get('deliberative_assembly') == 'royal_decree_reform' and
                          reforms.get('absolute_rule_vs_constitutional') == 'letat_cest_moi_reform' and
                          reforms.get('separation_of_power') == 'political_absolutism_reform' and
                          reforms.get('parliament_electorate_monarchy') == 'authoritarian_rule'):
                        # new_color = (136, 46, 114)
                        map_colors[new_color] = "Absolute Monarchy"
                    elif (reforms.get('parliamentary_vs_presidential') == 'parliamentary_reform' and
                          reforms.get('office_selection') == 'universal_suffrage_reform' and
                          reforms.get('question_of_dictatorship') == 'reinforce_republican_values_reform' and
                          reforms.get('political_parties_republic') in ('multi_party_system', 'two_party_system')):
                        # new_color = (25, 101, 176)
                        map_colors[new_color] = "Democratic Republic"
                    elif (reforms.get('parliamentary_vs_presidential') in ('presidential_reform', 'parliamentary_reform') and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') == 'single_party_system' and
                          reforms.get('ruling_class_republic') in ('democracy_reform', 'oligarchic_reform')):
                        # new_color = (123, 176, 223)
                        map_colors[new_color] = "Flawed Democracy"
                    elif (reforms.get('oligarchy_merchant_class_noble_elite') in ('trade_company_government', 'colonial_oligarchy_reform') and
                          reforms.get('parliamentary_vs_presidential') == 'parliamentary_reform' and
                          reforms.get('office_selection') == 'bureaucratic_aparatus_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') == 'colonial_oppression_system'):
                        # new_color = (119, 119, 119)
                        map_colors[new_color] = "Oppressive Colony"
                    elif (reforms.get('oligarchy_merchant_class_noble_elite') in ('trade_company_government', 'colonial_oligarchy_reform') and
                          reforms.get('parliamentary_vs_presidential') == 'parliamentary_reform' and
                          reforms.get('office_selection') == 'bureaucratic_aparatus_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') == 'single_party_system'):
                        # new_color = (192, 192, 192)
                        map_colors[new_color] = "Colony"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'appointment_by_committee_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') == 'single_party_system' and
                          reforms.get('ruling_class_republic') == 'military_government'):
                        # new_color = (202, 225, 172)
                        map_colors[new_color] = "Military Junta"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'appointment_by_committee_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') in ('dictatorial_rule', 'totalitarian_rule') and
                          reforms.get('ruling_class_republic') == 'military_government'):
                        # new_color = (137, 153, 117)
                        map_colors[new_color] = "Military Dictatorship"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'appointment_by_committee_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') == 'single_party_system' and
                          reforms.get('ruling_class_republic') == 'communist_government'):
                        # new_color = (219, 6, 11)
                        map_colors[new_color] = "Socalist Republic"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'appointment_by_committee_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') in ('dictatorial_rule', 'totalitarian_rule') and
                          reforms.get('ruling_class_republic') == 'communist_government'):
                        # new_color = (113, 25, 14)
                        map_colors[new_color] = "Communist Dictatorship"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'appointment_by_committee_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') in ('dictatorial_rule', 'totalitarian_rule') and
                          reforms.get('ruling_class_republic') == 'fascist_government'):
                        # new_color = (20, 20, 20)
                        map_colors[new_color] = "Fascist Dictatorship"
                    elif (reforms.get('parliamentary_vs_presidential') == 'presidential_reform' and
                          reforms.get('office_selection') == 'bureaucratic_aparatus_reform' and
                          reforms.get('question_of_dictatorship') == 'strengthen_executive_powers_reform' and
                          reforms.get('political_parties_republic') in ('dictatorial_rule', 'totalitarian_rule')):
                        # new_color = (60, 60, 60)
                        map_colors[new_color] = "Dictatorial Republic"
                    # Fallbacks:
                    elif len(values) == 1:
                        map_colors[new_color] = eu4.localisation[values[0]] or values[0]
                    elif len(values) >= 2:
                        map_colors[new_color] = eu4.localisation[values[1]] or values[1]
                    else:
                        map_colors[new_color] = ", ".join(values)

        # Discoveries:
        elif context.startswith("discovered_by_"):
            discovered_by = getattr(province, context) or []

            if discovered_by:
                new_color = get_color_from_string(str(discovered_by))
                map_colors[new_color] = ", ".join(discovered_by)
            else:
                new_color = (177, 160, 112)

        # Culture:
        elif context == "culture":
            culture = getattr(province, context)

            if culture:
                if culture.primary:
                    new_color = culture.primary.color # Return color of culture's primary nation
                else:
                    new_color = get_color_from_string(str(culture))

                map_colors[new_color] = eu4.localisation[culture.name] or culture.name

        # Otherwise, color province according to the attribute if found in history:
        else:
            attribute = getattr(province, context)

            if attribute:
                if hasattr(attribute, "color"):
                    new_color = attribute.color
                else:
                    new_color = get_color_from_string(str(attribute))

                if isinstance(attribute, list):
                    map_colors[new_color] = ", ".join(attribute)
                elif hasattr(attribute, "name"):
                    map_colors[new_color] = eu4.localisation[attribute.name] or attribute.name
                else:
                    map_colors[new_color] = eu4.localisation[attribute] or attribute

        return new_color

    # Main functions:
    @print_time
    def colors_loop():
        '''
        Changes colors of provinces.
        
        "primary_color" is the main color of provinces, while "striped_color" represents
        colored stripes over provinces, e.g. showing occupations.
        '''
        for color in image.getcolors():
            province = eu4.province(color)

            new_primary_color = get_province_color(province, primary_color)
            new_striped_color = get_province_color(province, secondary_color)

            # Fill the primary color:
            image.fillprimarycolor(color, new_primary_color)

            # Fill the secondary (striped) color:
            if province.is_impassable():
                image.fillstripedcolor(color, (122, 122, 122))

            elif primary_color == secondary_color == "religion" and province.owner.religion:
                image.fillstripedcolor(color, province.owner.religion.color)

            elif primary_color == secondary_color == "culture" and province.owner.primary_culture.primary:
                image.fillstripedcolor(color, province.owner.primary_culture.primary.color)

            else:
                image.fillstripedcolor(color, new_striped_color)

    @print_time
    def border_loop():
        '''
        Changes border color of provinces.
        
        Defaults to black for borders between countries, grey for borders within countries,
        and (if enabled and country is a subject) overlord color between countries.
        '''
        for color, value in image.color_bordering_pixels.items():
            province = eu4.province(color)
            attribute = getattr(province, primary_color)

            for col in value.keys():
                pro = eu4.province(col)
                attr = getattr(pro, primary_color)

                # Color external country borders with overlord's color:
                if (border_color == "overlord" and
                    is_included_country(attribute) and
                    attribute.overlord.exists()):
                    if attribute != attr:
                        new_border_color = attribute.overlord.color
                    else:
                        new_border_color = (64, 64, 64)
                # Color area borders with unique colors:
                elif border_color == "area":
                    if province.area != pro.area:
                        new_border_color = get_color_from_string(province.area)
                    else:
                        new_border_color = (64, 64, 64)
                # Color region borders with unique colors:
                elif border_color == "region":
                    if province.region != pro.region:
                        new_border_color = get_color_from_string(province.region)
                    else:
                        new_border_color = (64, 64, 64)
                # Color tribal territory borders:
                elif primary_color == "owner" and province.tribal_owner and province.tribal_owner != pro.tribal_owner:
                    new_border_color = province.tribal_owner.color
                elif primary_color == "owner" and pro.tribal_owner and province.owner == pro.tribal_owner:
                    new_border_color = province.owner.color
                # Same-colored provinces share a gray border:
                elif attribute == attr:
                    new_border_color = (64, 64, 64)
                else:
                    new_border_color = (0, 0, 0)

                value[col][:3] = new_border_color[:3]

    @print_time
    def image_layer_loop():
        '''
        Adds small images to provinces, e.g. star icons for capitals.
        '''
        for country in eu4.existing_countries():
            if country == country.capital.owner:
                center = country.capital.center
                center = (int(center[0]), int(center[1]))

                image.paste(center, image_path=os.path.join(root_path, "star.bmp"))
            else:
                log_this(f'{country.tag} ({country.name}) does not own its capital.')

    @print_time
    def adjacencies_layer_loop():
        '''
        Add lines representing adjacencies (straits, canals).
        '''
        for adjacency in eu4.adjacencies.adjacencies:
            if all(x != -1 for x in adjacency[4:6]):
                xy_1 = (adjacency[4], height - adjacency[5])
            else:
                xy_1 = eu4.province(adjacency[0]).center

            if all(x != -1 for x in adjacency[6:8]):
                xy_2 = (adjacency[6], height - adjacency[7])
            else:
                xy_2 = eu4.province(adjacency[1]).center

            if adjacency[2] == "sea":
                color = (255, 0, 0) # Red
            elif adjacency[2] == "canal":
                color = (0, 0, 255) # Blue
            else:
                color = (0, 255, 0) # Green

            image.line((xy_1, xy_2), fill=color, width=1)

    @print_time
    def text_layer_loop():
        '''
        Add text to provinces.
        '''
        for province in eu4.provinces():
            value, value_date = None, None

            # Province ID:
            if text_attribute == "province_id":
                image.text(province.center,
                           str(province.province_id),
                           font=ImageFont.truetype("arial.ttf"),
                           anchor="mm")
                continue
            # Province name:
            elif text_attribute == "name":
                value = province.name
            # Province name (under certain conditions):
            elif text_attribute.startswith("name_if_"):
                match = re.search("name_if_(.+)=(.+)", text_attribute)

                if match:
                    value = province.get_name_if(**{match.group(1): match.group(2)})
            # Get value from attribute in history:
            elif isinstance(text_attribute, str):
                if province.province_id not in eu4.provinces_history:
                    continue

                value, value_date = eu4.provinces_history.get_value(province.province_id,
                                                                    date,
                                                                    text_attribute,
                                                                    include_date=True)
            # Get values from several attributes:
            elif isinstance(text_attribute, list):
                value, value_date = [], ""

                for attr in text_attribute:
                    val, val_date = eu4.provinces_history.get_value(province.province_id,
                                                                    date,
                                                                    attr,
                                                                    include_date=True)

                    if not value_date:
                        value_date = str(val_date)

                    value.append(val)
            else:
                continue

            # Format value and paste onto image:
            if value:
                if not isinstance(value, list):
                    value = [value]

                for i, attr in enumerate(value.copy()):
                    value[i] = text_attribute \
                               if isinstance(text_attribute, list) \
                               else [text_attribute]

                    if attr is True:
                        value[i] += " = yes"
                    elif attr is False:
                        value[i] += " = no"

                text = ", ".join(str(attr) for attr in value)

                if add_text_date is True:
                    text = f"{value_date} - {text}"

                image.text(province.center,
                           f"{province.province_id}:\n{text}",
                           fill=get_color_from_string(text),
                           font=ImageFont.truetype("arial.ttf"),
                           anchor="mm")

    @print_time
    def big_text_layer_loop():
        '''
        Add text overlaying multiple provinces.
        '''
        def get_color_group(color, past_colors, color_group, attribute):
            province = eu4.province(color)

            if not province or color in past_colors or \
               attribute != getattr(province, primary_color):
                return

            past_colors.add(color)
            color_group.add(color)

            for col in image.color_bordering_pixels[color].keys():
                get_color_group(col, past_colors, color_group, attribute) # Recursive

        past_colors = set()

        for color in image.getcolors():
            province = eu4.province(color)
            color_group = set()

            if not province or color in past_colors:
                continue

            attribute = getattr(province, primary_color)

            if attribute:
                get_color_group(color, past_colors, color_group, attribute)

                if color_group:
                    if hasattr(attribute, "tag"):
                        attribute = attribute.tag
                    elif hasattr(attribute, "name"):
                        attribute = attribute.name
                    else:
                        attribute = str(attribute)

                    image.multitext(color_group, eu4.localisation.get(attribute) or attribute)

    @print_time
    def road_loop():
        '''
        Adds lines between provinces representing roads, highways and railroads.
        '''
        font = ImageFont.truetype("arial.ttf", size=20)

        for province in eu4.provinces():
            # Roads:
            if province.road:
                image.text(province.center, "x", fill=(255, 0, 0), font=font, anchor="mm")
            # Highways:
            elif province.highway:
                image.text(province.center, "x", fill=(0, 255, 0), font=font, anchor="mm")
            # Railroads:
            elif province.railroad:
                image.text(province.center, "x", fill=(0, 0, 255), font=font, anchor="mm")

            if province.color in image.color_bordering_pixels:
                # Iterate over neighboring colors:
                for prev_color in image.color_bordering_pixels[province.color].keys():
                    prev_province = eu4.province(prev_color)

                    if not prev_province:
                        continue

                    line_coordinates = (province.center, prev_province.center)
                    # Roads:
                    if province.road and prev_province.road:
                        image.line(line_coordinates, fill=(255, 0, 0), width=5)
                    # Highways:
                    elif province.highway and prev_province.highway:
                        image.line(line_coordinates, fill=(0, 255, 0), width=5)
                    # Railroads:
                    elif province.railroad and prev_province.railroad:
                        image.line(line_coordinates, fill=(0, 0, 255), width=5)

    @print_time
    def river_loop():
        '''
        Adds rivers to the map.
        '''
        river_path = game_directory.get_path("map/rivers.bmp")

        with Image.open(river_path) as img:
            img = img.convert("RGBA")
            river_layer = Image.new("RGBA", (img.width, img.height), (255, 255, 255, 0))

            if image.crop_value:
                river_layer = river_layer.crop(image.crop_value)

            pixel_data = img.load()
            pixel_list = [-1] * (img.width * img.height)

            # Only blue pixels wanted:
            for y in range(img.height):
                for x in range(img.width):
                    index = x + (y * img.width)
                    color = pixel_data[x, y]

                    if color in [(255, 255, 255, 255), (122, 122, 122, 255)]:
                        pixel_list[index] = (255, 255, 255, 0)
                    else:
                        pixel_list[index] = list(color[:3]) + [255]

            river_layer.putdata([tuple(x) for x in pixel_list])

            if scale != 1:
                image.river_layer = river_layer.resize((width * scale, height * scale),
                                                       resample=Image.Resampling.NEAREST)
            else:
                image.river_layer = river_layer

    @print_time
    def legend_loop():
        '''
        Adds a legend to the top-left of the map, explaining colors.
        '''
        def color_sort(item):
            hsl = colorsys.rgb_to_hls(item[0][0], item[0][1], item[0][2])

            return hsl[0] * 1000000 + hsl[1] + hsl[0] * 100 # TODO improve

        mcs = dict(sorted(map_colors.items(), key=color_sort))
        image.legend(mcs)

    # Run functions:
    colors_loop()
    border_loop()
    image_layer_loop()
    adjacencies_layer_loop()

    if text_attribute:
        text_layer_loop()

    if add_country_names is True:
        big_text_layer_loop()

    if add_roads is True:
        road_loop()

    if add_rivers is True:
        river_loop()

    if add_legend is True:
        legend_loop()

    # Save file:
    if not filename:
        output_path = os.path.join(root_path, "output")

        if not os.path.isdir(output_path):
            os.mkdir(output_path)

        filename = os.path.join(output_path, hashlib.sha256(image.tobytes()).hexdigest() + ".png")

    return_image = image.save(filename)

    return return_image
