import argparse
import pandas as pd
import math
import numpy as np
import sys
from pathlib import Path
from dotenv import dotenv_values

from vivid_api_ops import get_request, put_request, delete_request, patch_request
from utils import str2bool, read_json, get_yes_no_input, timing_decorator
from helpers import get_unique_matches, read_converted_sphinx_results, read_obs_file
from custom_logger import logger, create_logger

pd.options.mode.chained_assignment = None  # default='warn'


def load_endpoints():
    script_dir = Path(__file__).resolve().parent
    env_path = script_dir / ".env"
    return dotenv_values(env_path)


def push_observatory(obs, url, url_token):
  # records = [{name: obs}]
  
  # formatting records
  records = [{'name': obs}]
  
  # http request
  put_request(url=url, records=records, url_token=url_token)


@timing_decorator
def push_obsprofile(df, url, url_token):
  # records = [{dt: datetime string, flux: flux, energy: energy, observatory: observatory}, ...]
  
  # chunking results
  n = 1000
  list_df_chunks = [df[i:i+n] for i in range(0, len(df), n)]
  
  # pushing results for each chunk
  for df_chunk, i in zip(list_df_chunks, range(0, len(list_df_chunks))):
    logger.info(f'Pushing chunk {str(i)} of {str(len(list_df_chunks))}')
    
    # formatting records
    records = df_chunk.to_dict(orient='records')
    
    # http request
    put_request(url=url, records=records, url_token=url_token)


def push_catalog(catalog, url, url_token):
  # records = [{name: catalog}]
  
  logger.info(f'Adding catalog {catalog} to the catalog table')
  
  # formatting records
  records = [{'name': catalog}]
  
  # http request
  put_request(url=url, records=records, url_token=url_token)
  

def push_models(df, catalog, url, url_token):
  #records = [{name: model, keyname: model keyname, catalog: catalog}, ...]
  
  logger.info('Adding models to the model table')
  
  # only keeping df rows for unique model names
  df = df.drop_duplicates(subset=['model']).reset_index(drop=True)
  
  # renaming columns
  df = df.rename(columns={'model': 'name'})
  
  # converting into records format
  records = df[['name', 'keyname', 'catalog']].to_dict(orient='records')
  
  # http request
  put_request(url=url, records=records, url_token=url_token)


def push_energies(df, catalog, url, url_token):
  # records = [{value: energy, catalog: catalog}, ...]
  
  logger.info('Adding energies to the energy table')
  
  # getting list of unique energies within df, dropping NaNs, and sorting by value
  energies = sorted(df['energy'].dropna().unique().tolist())
  
  # converting into records format
  records = [{'value': e, 'catalog': catalog} for e in energies]
  
  # http request
  put_request(url=url, records=records, url_token=url_token)


def push_matches(df, catalog, url, url_token):
  # records = [{name: match status}, ...]
  
  logger.info('Adding matches to the matches table')
  
  # getting unique match statuses
  matches = get_unique_matches(df) # THIS TAKES LONG
  
  # formatting records
  records = [{'name': m, 'catalog': catalog} for m in matches]
  
  # http request
  put_request(url=url, records=records, url_token=url_token)


@timing_decorator
def push_results(df, url, url_token):
  # records = [{catalog: catalog, model: model, energy: energy, ...}, ...]
  
  logger.info('Adding results to the results table')
  
  # chunking results
  #n = 100
  n = 50
  list_df_chunks = [df[i:i+n] for i in range(0, len(df), n)]
  
  # pushing results for each chunk
  for df_chunk, i in zip(list_df_chunks, range(0, len(list_df_chunks))):
    logger.info(f'Pushing chunk {str(i)} of {str(len(list_df_chunks))}')
    
    # putting into records format
    records = df_chunk.to_dict(orient='records')

    # replace nan and inf values with None before JSON serialization
    # JSON does not support nan or inf (requests uses allow_nan=False),
    # so any such values in the SPHINX dataframe must be nullified
    sanitized_records = []
    for record in records:
        sanitized_record = {}
        for k, v in record.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                sanitized_record[k] = None
            else:
                sanitized_record[k] = v
        sanitized_records.append(sanitized_record)
    records = sanitized_records
 
    #df_chunk.head(400).to_json('chunker.json', orient='records', indent=2)
    #exit()
    #if i >= 10:
    #    exit()
    
    # http request
    put_request(url=url, records=records, url_token=url_token)


def print_catalogs():
  logger.info('Printing all catalog names from the database')
  
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # getting all catalogs from the catalogs table
  cats_in_db  = get_request(endpoints['CATALOGS'], None)
  print(cats_in_db)


def print_observatories():
  logger.info('Printing all observatory names from the database')
  
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # getting all catalogs from the catalogs table
  obs_in_db  = get_request(endpoints['OBSERVATORIES'], None)
  print(obs_in_db)


def print_matches(catalog):
  logger.info('Printing all match statuses from the database')
  
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # params object
  params = {'catalog': catalog}
  
  # getting all catalogs from the catalogs table
  mats_in_db  = get_request(endpoints['MATCHES'], params)
  print(mats_in_db)


def remove_catalog(url, catalog, url_token):
  # removing catalog
  logger.info(f'Deleting catalog {catalog} from the database')
  delete_request(url, {'name': catalog}, url_token)


def remove_observatory(url, obs, url_token):
  # removing observatory
  logger.info(f'Deleting observatory {obs} from the database')
  delete_request(url, {'name': obs}, url_token)


def delete_observatory(obs):
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # checking if observatory already exists
  check = check_if_observatory_exists(endpoints['OBSERVATORIES'], obs)
  if check:
    # removing old observatory
    remove_observatory(endpoints['OBSERVATORIES'], obs, endpoints['TOKEN'])
  else:
    logger.info(f'Observatory {obs} does not exist')


def check_if_catalog_exists(url, catalog):
  # getting all catalog names
  cats_in_db  = get_request(url, None)
  # returning boolean if catalog is already in the database
  return catalog in cats_in_db


def check_if_observatory_exists(url, obs):
  # getting all observatory names
  obs_in_db  = get_request(url, None)
  # returning boolean if observatory is already in the database
  return obs in obs_in_db


def delete_catalog(catalog):
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # checking if catalog already exists
  check = check_if_catalog_exists(endpoints['CATALOGS'], catalog)
  if check:
    # removing old catalog
    remove_catalog(endpoints['CATALOGS'], catalog, endpoints['TOKEN'])
  else:
    logger.info(f'Catalog {catalog} does not exist')


def replace_catalog(catalog, file_results='push_vivid_results.json'):
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # checking if catalog already exists
  check = check_if_catalog_exists(endpoints['CATALOGS'], catalog)
  if check:
    logger.info(f'Catalog {catalog} already exists')
    # removing old catalog
    #remove_catalog(endpoints['CATALOGS'], catalog, endpoints['TOKEN'])
  else:
    logger.info(f'Catalog {catalog} does not exist yet')
  
  # getting df from sphinx
  logger.info(f'Reading in results file: {file_results}')
  df = read_converted_sphinx_results(file_results)
  
  # adding new catalog name to the df
  df['catalog'] = catalog
  
  # adding new catalog
  push_catalog(catalog, endpoints['CATALOGS'], endpoints['TOKEN'])
  
  # adding models
  push_models(df, catalog, endpoints['MODELS'], endpoints['TOKEN'])
  
  # adding energies
  push_energies(df, catalog, endpoints['ENERGIES'], endpoints['TOKEN'])
  
  # adding matches
  push_matches(df, catalog, endpoints['MATCHES'], endpoints['TOKEN'])
  
  # adding results
  push_results(df, endpoints['RESULTS'], endpoints['TOKEN'])


def replace_observations(file_obs='push_vivid_obs.json'):
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # getting obs file
  df = read_obs_file(file_obs)
  
  # getting all observatory names
  observatories = df['observatory'].unique()
  
  # getting obs from df
  #obs = df['observatory'].values[0]
  
  # pushing observatories
  for obs in observatories:
    push_observatory(obs, endpoints['OBSERVATORIES'], endpoints['TOKEN'])
  
  # pushing obs profile
  push_obsprofile(df, endpoints['OBSPROFILES'], endpoints['TOKEN'])


def request_delete():
  logger.info('Deleting all tables from the database')
  
  # getting endpoints from .env file
  endpoints = load_endpoints()
  
  # deleting all tables from the db
  delete_request(endpoints['TABLES'], None, endpoints['TOKEN'])
  
  logger.info('Confirming if all tables were deleted')
  
  # getting all table names and lengths
  tables = get_request(endpoints['TABLES'], None)
  lengths = list(tables.values())
  
  # checking if table lengths are non-zero
  if any(value > 0 for value in lengths):
    for key, value in lengths:
      if value > 0:
        logger.warning(f'{key} table has length of {value}')
  else:
    logger.info('All tables are now empty')


def confirm_delete():
  # checks if user really wants to delete all tables
  logger.info('Prompting for confirmation to delete all tables from the database')
  confirm =  get_yes_no_input('Really delete all tables in the database (y/n)?')
  confirm = str2bool(confirm)
  logger.info(f'Selected {confirm}')
  if confirm:
    request_delete()


if __name__ == "__main__":
  
  parser = argparse.ArgumentParser(description='Testing for pushing to db')
  
  parser.add_argument('-ir', '--inputresults', help='File path to Conversion Code ' \
                                  'results json file', type=str,
                                  default='push_vivid_results.json', required=False)
  
  parser.add_argument('-io', '--inputobs', help='File path to Conversion Code ' \
                                  'observed profiles json file', type=str,
                                  default='push_vivid_obs.json', required=False)
  
  parser.add_argument('-d', '--delete', action='store_true', help='Deletes all ' \
                                  'tables from the database -- use carefully', required=False)
  
  parser.add_argument('-dc', '--delcat', help='Name for the catalog to delete',
                                  type=str, required=False)
  
  parser.add_argument('-do', '--delobs', help='Name for the observatory to delete',
                                  type=str, required=False)
  
  parser.add_argument('-c', '--catalog', help='Name for the catalog to be pushed',
                                  type=str, required=False)
  
  parser.add_argument('-o', '--observatory', action='store_true', help='Flag for ' \
                                  'replacing the observatory. Use any value for True, ' \
                                  'remove this arg for False', required=False)
  
  parser.add_argument('-pc', '--printcat', action='store_true', help='Prints all ' \
                                  'catalogs in the database', required=False)
  
  parser.add_argument('-po', '--printobs', action='store_true', help='Prints all ' \
                                  'observatories in the database', required=False)
  
  parser.add_argument('-pm', '--printmats', action='store_true', help='Prints all ' \
                                  'match statuses in the database', required=False)
  
  parser.add_argument('-v', '--verbose', action='store_true', help='Flag for ' \
                                  'printing steps to screen.  Use any value for True, ' \
                                  'remove this arg for False', required=False)
  
  args = parser.parse_args()
  
  # logger
  create_logger(args.verbose)
  
  # if printing catalogs
  if args.printcat:
    print_catalogs()
  
  # if printing observatories
  if args.printobs:
    print_observatories()
  
  # if printing matches
  if args.printmats:
    print_matches(args.catalog)
  
  # if wiping tables
  if args.delete:
    confirm_delete()
  
  # if deleting a catalog
  if args.delcat:
    delete_catalog(args.delcat)
  
  # if deleting an observatory
  if args.delobs:
    delete_observatory(args.delobs)
  
  # if replacing catalog
  if args.catalog and not args.printmats:
    replace_catalog(args.catalog, args.inputresults)
  
  # if replacing observatory
  if args.observatory:
    replace_observations(args.inputobs)
  
  if len(sys.argv) == 1:
    print('No arguments provided.  Try --help for options')
  
