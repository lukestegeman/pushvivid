import argparse
import pandas as pd
import numpy as np
import re

from utils import str2bool, read_json, compare_lists
from custom_logger import logger, create_logger

pd.options.mode.chained_assignment = None  # default='warn'


def _load_from_partitions(partition_path, date_start, date_end):
    """ Read only the date range needed directly from the partitioned
        Parquet data written by sphinxval, instead of loading the full
        flat SPHINX_evaluated.pkl into memory.

        Uses partition_io.py, VENDORED into this repo (conversion_code/
        partition_io.py) rather than imported live from the sphinxval
        repo. sphinxval, pushvivid, and mailsphinx are separate git
        repositories -- a live cross-repo import has no version pinning,
        is invisible to this repo's own tests, and breaks if sphinxval's
        internal layout changes. See partition_io.py's own module
        docstring for the full rationale. If you fix a bug in
        partition_io.py, propagate the same fix to all three vendored
        copies (sphinxval, pushvivid, mailsphinx).
    """
    import partition_io

    logger.info(f'Reading date range {date_start} to {date_end} directly '
        f'from partitions (no full flat pkl materialized).')
    df = partition_io.read_partitions_for_date_range(partition_path,
        'SPHINX_evaluated', 'Forecast Issue Time',
        start_date=date_start, end_date=date_end)
    return df


def format_dts(dts):
  # takes list of datetime string, converts to pd timestamp, converts to formatted string
  if dts:
    # converting to pd timestamps
    dts = [pd.to_datetime(d, format='%Y-%m-%dT%H:%M:%SZ') for d in dts]
    
    # removing NaT
    dts = [None if pd.isna(d) else d for d in dts]
    
    # converting to formatted strings
    # cant use arrays in sqlite, so format doesnt need to be converted during a get
    # request in the api, can use vivid's format here instead
    dts = [d.strftime('%Y-%m-%d %H:%M') for d in dts if d != None]
    return dts
  else:
    return None


def populate_time_profiles(df, file_mod_profs):
  # setting up df columns
  df[['preProfileX', 'preProfileY']] = None
  
  # read in json file for model profiles
  dict_model_profs = read_json(file_mod_profs)
  
  # getting profiles from dictionary
  df['preProfileX'] = df['Predicted Time Profile'].map(lambda x: dict_model_profs.get(x, {}).get('dates'))
  df['preProfileY'] = df['Predicted Time Profile'].map(lambda x: dict_model_profs.get(x, {}).get('fluxes'))
  
  # formatting datetime strings
  df['preProfileX'] = df['preProfileX'].apply(lambda x: format_dts(x))
  
  # dropping old column names
  df = df.drop(columns=['Forecast Source', 'Forecast Path', 'Predicted Time Profile'])
  
  return df


def create_obs_file(df, dct_obs_to_rename, file_obs_profs, save='push_vivid_obs.json'):
  
  # creating sub df of wanted columns
  df_obs = df[['energy', 'observatory', 'Observed Time Profile']]
  
  # exploding obs time profile lists
  df_obs = df_obs.explode(['Observed Time Profile', 'observatory'])
  
  # only keep rows that have unique df['Observed Time Profile']
  df_obs = df_obs.drop_duplicates(subset=['Observed Time Profile'])
  
  # renaming numbered observatories to just the base name
  for k, v in dct_obs_to_rename.items():
    df_obs.loc[df_obs['observatory'].str.contains(k), 'observatory'] = v
    df.loc[df['observatory'].str.contains(k), 'observatory'] = v
  
  # read obs profile json into a dict
  dict_obs_profs = read_json(file_obs_profs)
  
  # mapping dict to df to get df = energy: float, observatory: str, dt: [], flux: []
  df_obs['dt'] = df['Observed Time Profile'].map(lambda x: dict_obs_profs.get(x, {}).get('dates'))
  df_obs['flux'] = df['Observed Time Profile'].map(lambda x: dict_obs_profs.get(x, {}).get('fluxes'))
  
  # drop old obs profile columns
  df_obs = df_obs.drop(columns=['Observed Time Profile'])
  df = df.drop(columns=['Observed Time Profile'])
  
  # exploding dt and flux arrays into rows
  df_obs = df_obs.explode(['dt', 'flux'])
  
  # formatting datetime strings
  df_obs['dt'] = pd.to_datetime(df_obs['dt'], format='%Y-%m-%dT%H:%M:%SZ')
  df_obs = convert_dts_to_strings(df_obs)
  
  # drop any rows with null
  df_obs = df_obs.dropna().reset_index(drop=True)
  
  # saving to json file
  df_obs.to_json(save, orient='records', indent=2)
  
  return df


def save_output(df, outFile):
  save = outFile if '.json' in outFile else outFile + '.json'
  logger.info('Saving to output file: ' + save)
  df.to_json(save, orient='records', indent=2)


def convert_models(df, model_conversion):
  dct_models = {key: value['name'] for key, value in model_conversion.items()}
  df['model'] = df['Model'].map(lambda x: dct_models.get(x, x))
  
  return df


def convert_energy(df, dct_energy):
  #df['energy'] = df['Energy Channel Key'].map(lambda x: dct_energy.get(x, convert_energy_fallback(x)))
  df['energy'] = df['Energy Channel Key'].map(lambda x: dct_energy[x] if x in dct_energy else convert_energy_fallback(x))
  df = df.drop(columns=['Energy Channel Key'])
  return df


def convert_threshold(df, dct_threshold):
  #df['threshold'] = df['Threshold Key'].map(lambda x: dct_threshold.get(x, convert_threshold_fallback(x)))
  df['threshold'] = df['Threshold Key'].map(lambda x: dct_threshold[x] if x in dct_threshold else convert_threshold_fallback(x))
  df = df.drop(columns=['Threshold Key'])
  return df


def convert_energy_fallback(estring):
  # min.10.0.max.-1.0.units.MeV
  s = str(re.escape('min.'))
  e = str(re.escape('.max'))
  emin = float(re.findall(s+"(.*)"+e, estring)[0])
  return emin


def convert_threshold_fallback(tstring):
  # threshold.10.0.units.1 / (cm2 s sr)
  s = str(re.escape('threshold.'))
  e = str(re.escape('.units'))
  thresh = float(re.findall(s+"(.*)"+e, tstring)[0])
  return thresh

def convert_dts_to_strings(df):
  # converting datetimes to strings
  df_dt = df.select_dtypes(include=['datetime64'])
  dt_keys = list(df_dt.keys())
  
  for dt in dt_keys:
    df[dt] = df[dt].dt.strftime('%Y-%m-%dT%H:%M:%S.000Z').replace({'NaT': None})
  return df


def check_lists(sphinx_list, config_list):
  # checks if the items from sphinx are also in the config file and able to be converted
  diff = compare_lists(config_list, sphinx_list)
  if len(diff) > 0:
    logger.warning('Items not found in config file:  ' + str(diff))


def convert_to_model_keys(df, model_conversion):
  dct_models = {key: value['key'] for key, value in model_conversion.items()}
  df['keyname'] = df['Model'].map(lambda x: dct_models.get(x, x))
  return df

def do_conversion(inFile, df=pd.DataFrame(), outFileRes=None, outFileObs=None, configFile='cc_config.json',
  file_mod_profs='mod_profiles.json', file_obs_profs='obs_profiles.json', date_start=None, date_end=None,
  partition_path=None):

  logger.info('Conversion starting')

  # date_end IS THE LAST DAY OF THE RANGE, INCLUSIVE (YYYY-MM-DD), AS run_all_months.sh,
  # run_preparation.sh AND run_cron.sh PASS IT (MailSPHINX READS ITS END THE SAME WAY).
  # pd.to_datetime() PARSES A BARE DATE AS MIDNIGHT AT THE START OF THE DAY, AND BOTH THE PARTITION
  # READ (read_partitions_for_date_range'S end_ts) AND THE FILTER BELOW COMPARE WITH <=, SO MOVE THE
  # END TO THE LAST MICROSECOND OF THAT DAY TO INCLUDE ALL OF IT.
  if date_end:
      #POSITIONAL VALUE WITH AN EXPLICIT UNIT: pd.Timedelta(days=1) TRIGGERS NUMPY'S "GENERIC UNIT"
      #DeprecationWarning UNDER pandas 2.3 WITH numpy 2.5
      date_end = pd.Timestamp(date_end) + pd.Timedelta(1, unit='D') - pd.Timedelta(1, unit='us')

  # if the df is empty for some reason
  if df.empty:
    if partition_path:
      # READ ONLY THE REQUESTED DATE RANGE DIRECTLY FROM PARTITIONS --
      # AVOIDS EVER LOADING FULL HISTORY INTO MEMORY. THE DATE FILTER IS
      # ALREADY APPLIED BY read_partitions_for_date_range, SO THE
      # post-hoc FILTER BLOCK BELOW BECOMES A NO-OP FOR THIS PATH (IT'S
      # STILL SAFE TO RUN AGAIN -- FILTERING AN ALREADY-FILTERED
      # DATAFRAME BY THE SAME RANGE IS IDEMPOTENT).
      df = _load_from_partitions(partition_path, date_start, date_end)
      if df.empty:
        logger.warning(f'No data found in partitions for range '
            f'{date_start} to {date_end}.')
    elif inFile:
      logger.info('Reading in file ' + str(inFile))
      df = pd.read_pickle(inFile)
    else:
      logger.error('Dataframe is empty and no input file or partition path provided')
      exit()
  #dfks = df.columns.tolist()
  #for d in dfks:
  #  print(d)
  
  if date_start and date_end:
    dt_start = pd.to_datetime(date_start)
    dt_end = pd.to_datetime(date_end)
    df = df[(df['Forecast Issue Time'] >= date_start) & (df['Forecast Issue Time'] <= date_end)]
  elif date_start:
    dt_start = pd.to_datetime(date_start)
    df = df[df['Forecast Issue Time'] >= date_start]
  elif date_end:
    dt_end = pd.to_datetime(date_end)
    df = df[df['Forecast Issue Time'] <= date_end]
  
  # reading config file
  config = read_json(configFile)
  
  # only keeping wanted keys for this conversion
  renamed_keys = [key for key, value in config['keys_to_rename'].items()]
  profile_keys = ['Forecast Source', 'Forecast Path', 'Observed Time Profile', 'Predicted Time Profile']
  wanted_keys = ['Model', 'Energy Channel Key', 'Threshold Key', *profile_keys, *renamed_keys]
  df = df[wanted_keys]
  
  # converting model names
  sphinx_models = sorted(df['Model'].unique().tolist())
  config_models = [key for key, value in config['models_to_rename'].items()]
  
  check_lists(sphinx_models, config_models)
  df = convert_models(df, config['models_to_rename'])
  
  #creating key names from model names
  df = convert_to_model_keys(df, config['models_to_rename'])
  df = df.drop(columns=['Model'])
  
  # converting energy
  sphinx_energies = sorted(df['Energy Channel Key'].unique().tolist())
  config_energies = [key for key, value in config['energy_conversion'].items()]
  check_lists(sphinx_energies, config_energies)
  df = convert_energy(df, config['energy_conversion'])
  
  # converting threshold
  sphinx_thresholds = sorted(df['Threshold Key'].unique().tolist())
  config_thresholds = [key for key, value in config['threshold_conversion'].items()]
  check_lists(sphinx_thresholds, config_thresholds)
  df = convert_threshold(df, config['threshold_conversion'])
  
  # renaming keys so they're shorter and easier to use
  df = df.rename(columns=config['keys_to_rename'])
  
  # renaming long match values
  matchKeys = [k for k in df.keys().tolist() if 'mat' in k[0:3]]
  df[matchKeys] = df[matchKeys].replace(config['matches_to_rename'])
  
  # using index as event id
  df = df.rename_axis('eventId').reset_index()
  
  # reading in model time profiles from model map json
  df = populate_time_profiles(df, file_mod_profs)
  
  # creating json file with observation profiles for push vivid
  df = create_obs_file(df, config['observatories_to_rename'], file_obs_profs, outFileObs)
  
  # converting datetimes to strings
  df = convert_dts_to_strings(df)
  
  # converting NaNs to None
  df = df.replace({np.nan: None})
  
  # writing to json file
  if outFileRes:
    logger.info(f'Saving to {outFileRes}')
    df.to_json(outFileRes, orient='records', indent=2)
  
  logger.info('Conversion done')
  
  return df


if __name__ == '__main__':
  parser = argparse.ArgumentParser(description='Converts SPHINX output to ' \
                                                      'VIVID database formats')
  
  parser.add_argument('-i', '--input', help='File path to SPHINX pkl file. '
                                  'Not needed if --PartitionPath is given.', required=False)
  
  parser.add_argument('-pp', '--PartitionPath', help='Directory holding sphinxval\'s '
                                  'partitioned SPHINX_evaluated data. If given, only the '
                                  'requested date range (--start/--end) is read directly '
                                  'from partitions -- the full flat pkl is never loaded. '
                                  'Takes precedence over -i/--input if both are given.',
                                  type=str, required=False)
  
  parser.add_argument('-or', '--outputres', help='File name for saving',
                                  default='push_vivid_results.json', required=False)
  
  parser.add_argument('-oo', '--outputobs', help='File name for saving',
                                  default='push_vivid_obs.json', required=False)
  
  parser.add_argument('-c', '--config', help='Config file', default='cc_config.json', \
                                  required=False)
  
  parser.add_argument('-fm', '--filemod', help='File containing model time ' \
                                  'profiles', default='model_profiles.json', required=False)
  
  parser.add_argument('-fo', '--fileobs', help='File containing observed time ' \
                                  'profiles', default='observed_profiles.json', required=False)
  
  parser.add_argument('-v', '--verbose', action='store_true', help='Flag for ' \
                                  'printing steps to screen.  Use any value for True, ' \
                                  'remove this arg for False', required=False)
  
  parser.add_argument('-sd', '--start', help='Start datetime string ' \
        '(YYYY-MM-DD)', type=str)

  parser.add_argument('-ed', '--end', help='End date (YYYY-MM-DD), inclusive: the last day ' \
      'of the range', type=str)
  
  args = parser.parse_args()
  
  # logger
  create_logger(args.verbose)
  
  if not args.input and not args.PartitionPath:
    logger.error('Must provide either -i/--input (pkl file) or -pp/--PartitionPath.')
    exit()
  
  do_conversion(args.input, pd.DataFrame(), args.outputres, args.outputobs, args.config,
      args.filemod, args.fileobs, args.start, args.end, args.PartitionPath)
