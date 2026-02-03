import neo4j
from .config import config

_driver = None

def get_driver():
    global _driver
    if _driver is None:
        _driver = neo4j.GraphDatabase.driver(
            config.NEO4J_URI,
            auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
        )
    return _driver

def close_driver():
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None
