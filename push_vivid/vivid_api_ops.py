import requests
import json


def get_request(url, params):
  # url = api endpoint
  # params = dict of query parameters with keys as table column names
  
  headers = {'Content-Type': 'application/json'}
  response = requests.get(url, params=params, headers=headers)

  if response.status_code == 200:
    ret = response.json()
  else:
    ret = None
    print(f"Error: {response.status_code}")
  
  return ret


def put_request(url, records, url_token):
  # url = api endpoint
  # records = table data in record format [{key: val}, ...]
  
  session = requests.Session()
  response = session.get(url_token)
  csrf_token = response.json()['csrf_token']
  
  headers = {'Content-Type': 'application/json', 'X-CSRFToken': csrf_token}
  response = session.put(url=url, json=records, headers=headers)
  
  if response.status_code == 200:
    ret = response.json()
  else:
    ret = None
    print(f"Error: {response.status_code}")
    with open('err.json', 'w') as f:
        json.dump(records, f)
    exit()
  
  return ret


def delete_request(url, params, url_token):
  # url = api endpoint
  # params = dict of query parameters with keys as table column names
  
  session = requests.Session()
  response = session.get(url_token)
  csrf_token = response.json()['csrf_token']
  
  headers = {'Content-Type': 'application/json', 'X-CSRFToken': csrf_token}
  response = session.delete(url=url, json=params, headers=headers)
  
  if response.status_code == 200:
    ret = response.json()
  else:
    ret = None
    print(f"Error: {response.status_code}")
  
  return ret


def patch_request(url, params, url_token):
  # url = api endpoint
  # params = {<column name>: {'old': <old value>, 'new': <new value>}}
  
  session = requests.Session()
  response = session.get(url_token)
  csrf_token = response.json()['csrf_token']
  
  headers = {'Content-Type': 'application/json', 'X-CSRFToken': csrf_token}
  response = requests.patch(url=url, json=params, headers=headers)
  
  if response.status_code == 200:
    ret = response.json()
  else:
    ret = None
    print(f"Error: {response.status_code}")
  
  return ret

