from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine("sqlite:///dss.db", connect_args={"check_same_thread": False})
Session = sessionmaker(bind=engine)

Base = declarative_base()

def get_db():
    return Session()