'''
Module handles logging things to error log.
'''

import os

ERROR_LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
open(ERROR_LOG_PATH, "w", encoding="ansi").close() # Create empty file

def log_this(string: str):
    '''
    Append given string to log.
    '''
    with open(ERROR_LOG_PATH, "a", encoding="ansi") as fp:
        fp.write(f'{string}\n\n')
