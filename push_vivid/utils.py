import argparse
import json
from functools import wraps
import time

from custom_logger import logger


def str2bool(v):
    # converts typical true false strings to boolean True False
    if isinstance(v, bool):
        return v
    if v.lower() in ('yes', 'true', 't', 'y', '1'):
        return True
    elif v.lower() in ('no', 'false', 'f', 'n', '0'):
        return False
    else:
        raise argparse.ArgumentTypeError('Boolean value expected.')


def read_json(file):
  with open(file) as file:
    contents = json.load(file)
  return contents


def get_yes_no_input(prompt):
  while True:
    user_input = input(prompt).lower()
    if user_input in ['y', 'n']:
      return user_input
    else:
      print('Invalid input. Please enter y or n')


def timing_decorator(func):
    """
    A decorator to measure the execution time of a function.
    """
    @wraps(func)  # preserves the original function's metadata
    def wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        execution_time = end_time - start_time
        logger.info(f"Function '{func.__name__}' executed in {execution_time:.4f} seconds")
        return result
    return wrapper
