import os
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.automap import automap_base
from decouple import config

LocalDev = config('LocalDev', cast=bool)

if LocalDev:
    base_dir = os.path.dirname(os.path.abspath(__file__)) # Path to the 'database' folder
    db_path = os.path.join(base_dir, '../../Amin/db.sqlite3') 
    print(db_path) # Navigate to 'db.sqlite3'
    DataBasePath = f'sqlite:///{db_path}'
else:
    DataBasePath = f'mysql://{config("DB_USER")}:{config("DB_PASSWORD")}@{config("DB_HOST")}:{config("DB_PORT")}/{config("DB_NAME")}'


engine = create_engine(DataBasePath) # echo=True

metadata = MetaData()
metadata.reflect(engine)

Base = automap_base(metadata=metadata)
Base.prepare()

Session = sessionmaker(bind=engine, expire_on_commit=False)
print(Base)

print(Base.classes.keys())

CustomUser = Base.classes.user_module_customuser
SearchModel = Base.classes.youtube_module_searchmodel
VideoResult = Base.classes.youtube_module_videoresult

