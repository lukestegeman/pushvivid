# Push VIVID

**Push VIVID** is a script that takes converted SPHINX output from Conversion Code and pushes it to VIVID's database using VIVID's API.

### Input File
Push VIVID uses the files outputted by Conversion Code.  By default, the file of converted SPHINX results is named `push_vivid_results.json`, and the file of observed profiles is named `push_vivid_obs.json`.

### API Endpoints
The file `.env-example` is an example `.env` file containing the endpoints of VIVID's API.  These endpoints are different depending on where the API is running (i.e., testing locally or testing on the CCMC server).  Change the URLs and port number depending on the API environment, and rename the file to `.env` prior to running `push_vivid.py`.

### How to Run
Push VIVID serves different functions depending on how the user needs to interact with VIVID's database.  These fall into three categories:  pushing a catalog, pushing observations, and uh oh I messed up bad.

#### Pushing a Catalog

To determine which catalogs (set of SPHINX results) are in VIVID's database, use the following command to print the catalogs to screen:
```
python3 push_vivid.py -pc
```

To delete a catalog from the database, use the following command:

```
python3 push_vivid.py -dc <catalog name>
```

To push a new catalog, use the following command.  Note that if the catalog already exists, then it will be appended with duplicates removed based on catalog, model name, energy, and prediction issue time.  To replace the catalog, use the delete command first (as a separate command).  This command requires the JSON file of converted SPHINX results outputted by Conversion Code.

```
python3 push_vivid.py -c <catalog name> -ir <path/to/push_vivid_results.json>
```

#### Pushing Observations

Observations to push refer to the observed time profiles that were used with SPHINX for a validation study.  To determine which observatories are in VIVID's database, use the following command:

```
python3 push_vivid.py -po
```

To delete an observatory from the database, use the following command:

```
python3 push_vivid.py -do <observatory name>
```

To push observations, use the following command.  Note that if the observatory already exists, then it will be appended with duplicates removed based on observatory, energy, and datetime.  To replace the observatory and all of its time profiles, use the delete command first (as a separate command).    This command requires the JSON file of observed profiles outputted by Conversion Code.  The name of the observatory is read directly from the file.

```
python3 push_vivid.py -o -io <path/to/push_vivid_obs.json>
```

#### Uh Oh I Messed Up Bad

To delete every table within VIVID's database, use the following command.  There is a confirmation prompt to help ensure this is done manually and only when needed.

```
python3 push_vivid.py -d
```

#### Other Arguments

Add `-v` to the end of the any command to print logs to the screen.

### Important
Besides the `-v`, `-pc`, `-po`, `ir`, and `io` arguments, using more than one of the remaining arguments within the same command is not recommended.

