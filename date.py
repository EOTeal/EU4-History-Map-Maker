'''
Module include class for handling dates in Paradox's format (ex. "1500.12.31").
'''

import re

class Date:
    '''
    Class for handling dates in Paradox's format (ex. "1500.12.31").
    '''
    def __init__(self, string=None):
        match = None

        if string:
            match = re.search(r'((\d+)\.(\d+)\.(\d+))', string)
        elif string is None:
            match = re.search(r'((\d+)\.(\d+)\.(\d+))', "1.1.1")

        if match:
            self.date = match.group(1)
            self.year = int(match.group(2))
            self.month = int(match.group(3))
            self.day = int(match.group(4))
        else:
            raise ValueError(f"no date found in {string!r}")

    def __repr__(self):
        return self.date

    def _get_month_length(self):
        month_length = {
            1: 31,
            2: 28,
            3: 31,
            4: 30,
            5: 31,
            6: 30,
            7: 31,
            8: 31,
            9: 30,
            10: 31,
            11: 30,
            12: 31
        }

        return month_length[self.month]

    def next_year(self, increment=1):
        '''
        Returns Date object with year incremented by one.
        '''
        return Date(f"{self.year + increment}.{self.month}.{self.day}")

    def last_year(self, increment=1):
        '''
        Returns Date object with year de-incremented(?) by one.
        '''
        return Date(f"{self.year - increment}.{self.month}.{self.day}")

    def next_month(self, increment=1):
        '''
        Returns Date object with month incremented by one.
        '''
        new_year = self.year
        new_month = self.month + increment
        new_day = self.day

        while new_month > 12:
            new_year = new_year + 1
            new_month = new_month - 12
            new_day = 1

        return Date(f"{new_year}.{new_month}.{new_day}")

    def last_month(self, increment=1):
        '''
        Returns Date object with month de-incremented(?) by one.
        '''
        new_year = self.year
        new_month = self.month - increment
        new_day = self.day

        while new_month < 1:
            new_year = new_year - 1
            new_month = new_month + 12
            new_day = 1

        return Date(f"{new_year}.{new_month}.{new_day}")

    def __int__(self):
        return int(f"{str(self.year).zfill(4)}{str(self.month).zfill(2)}{str(self.day).zfill(2)}")

    def __lt__(self, other):
        return int(self) < int(other)

    def __le__(self, other):
        return int(self) <= int(other)

    def __eq__(self, other):
        return int(self) == int(other)

    def __ne__(self, other):
        return int(self) != int(other)

    def __gt__(self, other):
        return int(self) > int(other)

    def __ge__(self, other):
        return int(self) >= int(other)
