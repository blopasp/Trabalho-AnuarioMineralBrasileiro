'''
Variables
'''

import os
from dotenv import load_dotenv


dotenv_path = os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, '.env.local')
load_dotenv(dotenv_path=dotenv_path)


MYSQL_ROOT_PASSWORD = os.environ.get("MYSQL_ROOT_PASSWORD")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE")
MYSQL_PORTS = os.environ.get("MYSQL_PORTS")
MYSQL_HOST = os.environ.get("MYSQL_HOST")
MYSQL_USER = os.environ.get("MYSQL_USER")
PATH_SQL_CREATE_TABLES = os.environ.get("PATH_SQL_CREATE_TABLES")
PATH_DATASET = os.environ.get("PATH_DATASET")
