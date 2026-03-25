import pymysql
from src.core.config import settings

def get_mysql_connection(db=None):
    kwargs = {
        'host': settings.MYSQL_HOST,
        'user': settings.MYSQL_USER,
        'password': settings.MYSQL_PASSWORD,
        'port': settings.MYSQL_PORT
    }
    if db:
        kwargs['database'] = db
    return pymysql.connect(**kwargs)
