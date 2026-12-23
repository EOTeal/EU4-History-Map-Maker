'''
Module handles logging things to error log.
'''

import os

ERROR_LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
open(ERROR_LOG_PATH, "w", encoding="ansi").close() # Create empty file
LOG_HISTORY = set()

def log_this(string: str):
    '''
    Append given string to log.
    '''
    LOG_HISTORY.add(string)

    with open(ERROR_LOG_PATH, "a", encoding="ansi") as fp:
        fp.write(f'{string}\n\n')

def log_this_once(string: str):
    '''
    Append given string to log, if it hasn't been logged before.
    '''
    if string not in LOG_HISTORY:
        log_this(string)
