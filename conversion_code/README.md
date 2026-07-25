# Conversion Code

**Conversion Code** is a script that converts SPHINX output to a format usable by VIVID.

### Conversions
Conversion Code converts the following:
- Energies from strings to floats
- Thresholds from strings to floats
- Observatories from numbered name to base name (e.g., GOES-XX to GOES)
- Shortens key names, removes special characters, makes them URL-friendly, and gives them naming patterns
- Shortens long match statuses
- Gives each model a short display name for VIVID's sidebar and a shortened URL-friendly key name

### Important
New models ran through SPHINX that are not in the Conversion Code config file may cause issues.  The Conversion Code logs a warning, passes the original model name, and gives the key name the same name.  If the name is not URL-friendly, it may cause issues for VIVID when trying to access the model results from the database.  For energies and thresholds, the conversion from string to float should work as long as the string format is the consistent.  To avoid any issues, make sure to add any new models, model key names, energies, thresholds, and observatories to the config file.

### Input Files
Conversion Code uses three files outputted by SPHINX:
- `SPHINX_evaluated.pkl`
- `model_profiles.json`
- `observed_profiles.json`

### How to Run
Use the following command:
```
python3 cc_main.py -i path/to/SPHINX_evaluated.pkl -fm path/to/model_profiles.json -fo path/to/observed_profiles.json
```

Add `-v` to the end of the above command to print logs to the screen.
