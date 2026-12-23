'''
Module includes dedicated decorator functions.
'''

import time

# Optional, but looks pretty:
try:
    from rich import print # pylint: disable=redefined-builtin
    HAS_RICH = True
except ModuleNotFoundError:
    HAS_RICH = False

def print_time(func):
    '''
    Prints the duration of a function running.
    '''
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)

        if HAS_RICH:
            print(f"Running [bright_yellow]{func.__qualname__}[/bright_yellow]", end=" ")
            print(f"(took [bright_yellow]{time.time() - start_time:.2f}s[/bright_yellow])")
        else:
            print(f"Running {func.__qualname__}", end=" ")
            print(f"(took {time.time() - start_time:.2f}s)")

        return result

    return wrapper
