"""Share one engine; open a new transaction for each request."""
import os
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker


def connect():
    url = URL.create("mysql+pymysql", username="inventory",
                     password=os.environ["MYSQL_PASSWORD"],
                     host=os.getenv("MYSQL_HOST", "127.0.0.1"),
                     port=int(os.getenv("MYSQL_PORT", "3307")), database="hbntory")
    return sessionmaker(create_engine(url, pool_pre_ping=True))
