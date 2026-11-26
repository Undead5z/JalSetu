import argparse
from pathlib import Path
from app.data_pipeline.chirps_annual import import_chirps_annual
from app.db.session import SessionLocal
parser=argparse.ArgumentParser(description='Extract and import verified CHIRPS v3 annual district rainfall.')
parser.add_argument('netcdf',type=Path);parser.add_argument('boundaries',type=Path)
args=parser.parse_args()
with SessionLocal() as db:
 result=import_chirps_annual(db,args.netcdf,args.boundaries)
 print({'created':result['created'],'unchanged':result['unchanged']})
 for item in result['records']:print(item)
