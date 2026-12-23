'''
An explanatory example of how to use the script.
'''

import os

from main import make_map, make_gif

if __name__ == "__main__":
    # Following list represents the load order of mods,
    # and included are some examples of popular mods from the Steam workshop.
    # Paths to locally installed/created mods can of course also be added.

    # It is recommended to create a "EU4_PATH" environment variable, set to your local EU4
    # installation path (e.g. "...steammaps/common/Europa Universalis IV"),
    # or just pasting the path as a string.
    directory = [
        os.path.join(os.environ["EU4_MODS"], "EFmod"),
        os.path.join(os.environ["EU4_WORKSHOP"], "217416366"), # Extended Timeline
        # os.path.join(os.environ["EU4_WORKSHOP"], "1908400374"), # Ante Bellum
        # os.path.join(os.environ["EU4_WORKSHOP"], "684459310"), # Voltaire's Nightmare
        # os.path.join(os.environ["EU4_WORKSHOP"], "276456014"), # Game of Thrones
        os.environ["EU4_PATH"]
    ]

    # Following dict can be used to crop the world map to a particular
    # segment, coordinates being pixels in the provinces.bmp file.
    crop_areas = { # (For Extended Timeline's map specifically)
        "": None,
        "europe": (2229, 0, 3528, 724),
        "north_america": (0, 0, 2304, 1188),
        "south_america": (1165, 997, 2200, 2303),
        "africa": (2231, 674, 3577, 1900),
        "india": (3577, 686, 4221, 1310),
        "oceania": (4120, 852, 5631, 2085),
        "asia": (3170, 0, 5631, 1484),
        "china": (3782, 341, 4902, 1167)
    }

    if True:
        # Following is the function that does all the work.
        # It has a LOT of potential parameters, not all being documented here...
        new_map = make_map(
            directory, # List that includes paths to wanted directories.
            image = None, # Existing "ImageMap" object, if wanted as input (Optional).
            crop = crop_areas[""], # Crop the final image (Optional).
            scale = 1, # Multiplies width and height with this value.
            filename = "", # Path and name of the saved image, defaults to an output folder with placeholder name.
            date = "2026.1.1", # Date in history to generate.
            primary_color = "owner", # Decides main color of provinces, can be most attributes from history ("owner", "culture", "religion", etc.)
            secondary_color = "cores", # Decides secondary color ("occupation stripes") of provinces, can be most attributes from history ("controller", "culture", "religion", etc.)
            border_color = "", # Decides colors of borders between provinces, options include "overlord", "area", "region" (Optional).
            text_attribute = "", # Text to overlay over provinces, can be most attributes from history ("capital", "religion", "cores", etc.) (Optional).
            target_country = None, # Limit coloring the world to provinces owned by a tag in this list (Optional).
            add_text_date = False, # Include date of last change to province text (Optional).
            add_country_names = False, # Include names of countries, overlayed on multiple provinces (Optional).
            add_roads = False, # Add road/railroad (Extended Timeline buildings) layer to final image (Optional).
            add_rivers = False, # Add river layer to final image (Optional).
            add_legend = False # Add a legend explaining colors (Optional).
        )
    else:
        new_map = make_gif(
            directory, # List that includes paths to wanted directories.
            image = None, # Existing "ImageMap" object, if wanted as input (Optional).
            crop = crop_areas[""], # Crop the final image (Optional).
            scale = 1, # Multiplies width and height with this value.
            filename = "", # Path and name of the saved image, defaults to an output folder with placeholder name.
            start_date = "1940.1.1", # Date in history to generate.
            end_date = "1946.1.1", # Date in history to generate.
            primary_color = "owner", # Decides main color of provinces, can be most attributes from history ("owner", "culture", "religion", etc.)
            secondary_color = "controller", # Decides secondary color ("occupation stripes") of provinces, can be most attributes from history ("controller", "culture", "religion", etc.)
            border_color = "overlord", # Decides colors of borders between provinces, options include "overlord", "area", "region" (Optional).
            text_attribute = "", # Text to overlay over provinces, can be most attributes from history ("capital", "religion", "cores", etc.) (Optional).
            target_country = None, # Limit coloring the world to provinces owned by a tag in this list (Optional).
            add_text_date = False, # Include date of last change to province text (Optional).
            add_country_names = False, # Include names of countries, overlayed on multiple provinces (Optional).
            add_roads = False, # Add road/railroad (Extended Timeline buildings) layer to final image (Optional).
            add_rivers = False, # Add river layer to final image (Optional).
            add_legend = False, # Add a legend explaining colors (Optional).
            frame_duration = 200
        )

    new_map.show() # Open the image in default image editor on completion
