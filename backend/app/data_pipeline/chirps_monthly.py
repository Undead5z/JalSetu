import hashlib,json
from calendar import monthrange
from datetime import date
from pathlib import Path
import numpy as np,xarray as xr
from shapely import contains_xy
from shapely.geometry import shape
from sqlalchemy import select
from app.data_pipeline.chirps_annual import DISTRICTS,_boundaries
from app.models.entities import DatasetSource,Region,RainfallObservation
ID='chirps-v3-monthly-user-supplied'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(db,root,boundaries):
 b=_boundaries(Path(boundaries));files=sorted(Path(root).glob('chirps-v3.0.*.monthly.nc'));out=[]
 src=db.scalar(select(DatasetSource).where(DatasetSource.source_identifier==ID))
 if not src: src=DatasetSource(name='CHIRPS Version 3.0 monthly precipitation',source_identifier=ID,provider='UCSB Climate Hazards Center',license=None,version='3.0',access_url='https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/global/netcdf/by_year/',source_metadata={});db.add(src);db.flush()
 regs={r.district:r for r in db.scalars(select(Region).where(Region.region_type=='district')).all()};created=unchanged=0
 for f in files:
  with xr.open_dataset(f,engine='h5netcdf') as d:
   v=d['precip'];
   if v.attrs.get('units')!='mm/month' or v.attrs.get('time_step')!='month':raise ValueError(f'Unverified monthly semantics {f}')
   minx,miny,maxx,maxy=np.array([shape(g).bounds for g in b.values()]).reshape(-1,4).T;sub=v.sel(latitude=slice(float(min(miny)),float(max(maxy))),longitude=slice(float(min(minx)),float(max(maxx)))).load();glon,glat=np.meshgrid(sub.longitude.values,sub.latitude.values)
   for district,g in b.items():
    mask=contains_xy(shape(g),glon,glat);cells=int(mask.sum());weights=np.cos(np.deg2rad(glat[mask]))
    for i,t in enumerate(sub.time.values):
     dt=date.fromisoformat(str(t)[:10]);vals=sub.isel(time=i).values[mask];valid=np.isfinite(vals)
     if not valid.any():continue
     value=float(np.average(vals[valid],weights=weights[valid]));existing=db.scalar(select(RainfallObservation).where(RainfallObservation.source_id==src.id,RainfallObservation.region_id==regs[district].id,RainfallObservation.observation_date==dt,RainfallObservation.measurement_type=='monthly_precipitation'))
     q={'valid_grid_cells':int(valid.sum()),'missing_grid_cells':int((~valid).sum()),'polygon_grid_cells':cells,'valid_cell_coverage_percent':100*int(valid.sum())/cells,'aggregation':'cosine-latitude area-weighted mean; grid-centre inclusion'}
     if not existing:db.add(RainfallObservation(source_id=src.id,region_id=regs[district].id,observation_date=dt,period_start=dt,period_end=date(dt.year,dt.month,monthrange(dt.year,dt.month)[1]),measurement_type='monthly_precipitation',value=value,unit='mm/month',method=q['aggregation'],quality_metadata=q,dataset_version='3.0',provenance={'source_filename':f.name,'sha256':sha(f),'source_url':src.access_url},is_estimated=True,geometry_geojson=b[district]));created+=1
     else:unchanged+=1
     out.append((district,dt,value,q['valid_cell_coverage_percent']))
 db.commit();return created,unchanged,out
