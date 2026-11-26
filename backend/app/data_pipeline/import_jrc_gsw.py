import argparse
from pathlib import Path
from app.db.session import SessionLocal
from app.data_pipeline.jrc_gsw import import_monthly
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('boundaries',type=Path);a=p.parse_args()
with SessionLocal() as db:
 r=import_monthly(db,a.root,a.boundaries);print({'created':r['created'],'unchanged':r['unchanged']});print(r['results'][:4])
