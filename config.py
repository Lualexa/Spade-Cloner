import logging, yaml, os
from typing import Any
from datetime import datetime

from logger import Logger


archive_directory:str
token: str
admin_ids: list[int]

def load():
    global _object, archive_directory, token, admin_ids
    config_filename = "config.yaml"
    with open(config_filename, "r") as file:
        _object = yaml.safe_load(file)

        archive_directory= _object["ArchiveDirectory"]
        token  =           _object["Token"] # OMG Femtanyl reference ????!!?!?!?
        admin_ids =  _object["Admins"]
        
    