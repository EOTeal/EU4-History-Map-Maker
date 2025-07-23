The EU4 History Map Maker can be used for testing and debugging world history in Europa Universalis IV while developing mods, or to simply make neat-looking minimalist maps of the game for fun.

![alt text](https://github.com/EOTeal/EU4-History-Map-Maker/blob/main/example.png "Example generated from vanilla 1444.11.11 start date")

This repo includes scripts which read and intepret data from local EU4 game files to generate highly customizable maps of any given date in the game's timeline. It mainly interprets country/province history files, but cannot read save files. See "example.py" to begin, it explains how to specify target directories and different parameters of the "make_map" function.

## Requirements:
- Requires the Pillow library
- (Optional) Rich library (for fancier text output)