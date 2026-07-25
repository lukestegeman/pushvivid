import argparse
import json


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
  with open(file) as f:
    d = json.load(f)
  return d


def compare_lists(lst1, lst2):
  return list(set(lst2).difference(lst1))
