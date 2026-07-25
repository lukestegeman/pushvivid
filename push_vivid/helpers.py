import pandas as pd
import numpy as np

from utils import read_json


def get_unique_matches(df):
  # gets unique match values into a sorted list
  matchKeys = [k for k in df.keys().tolist() if 'mat' in k[0:3]]
  matches = [df[k].unique().tolist() for k in matchKeys]
  # flattening
  matches = [item for items in matches for item in items]
  # getting unique items in list
  matches = list(set(matches))
  # removing '' and None
  matchesToRemove = ['', None]
  matches = [m for m in matches if m not in matchesToRemove]
  # sorting
  matches = sorted(matches)
  return matches


def read_converted_sphinx_results(file_results):
  # reading into df
  df = pd.read_json(file_results, orient='records')
  
  # converting NaNs to None
  df = df.replace({np.nan: None})
  
  # converting 0 and 1 to booleans
  df[['obsAllClear', 'preAllClear']] = df[['obsAllClear', 'preAllClear']].replace({0: False, 1: True})
  
  return df


def read_obs_file(file_obs):
  # reading observed profiles json into a dict
  dct = read_json(file_obs)
  
  # reading into df
  df = pd.DataFrame.from_dict(dct)
  
  return df
