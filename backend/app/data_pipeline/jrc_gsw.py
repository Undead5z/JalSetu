"""Windowed district aggregation for documented JRC Global Surface Water monthly-history classes.
JRC GSW monthly-history: 0=no observation, 1=valid non-water, 2=detected water.
Summary layers are intentionally not converted into observations.
"""
import hashlib
import json
from datetime import date
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from pyproj import Geod
from shapely.geometry import shape
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import DatasetSource, Region, SurfaceWaterObservation

MONTHLY_PREFIX='monthlyhistory_70E_20N_v1_5_'
SOURCE_ID='jrc-gsw-v1-5-monthly-history'
GEOD=Geod(ellps='WGS84')

def sha256(path:Path):
 d=hashlib.sha256()
 with path.open('rb') as f:
  for x in iter(lambda:f.read(1024*1024),b''): d.update(x)
 return d.hexdigest()

def pixel_row_areas(transform, height):
 """WGS84 geodesic pixel area for each selected raster row, in km²."""
 dx=transform.a; rows=np.arange(height); top=transform.f+rows*transform.e; bottom=top+transform.e
 out=[]
 for y1,y2 in zip(top,bottom):
  area,_=GEOD.polygon_area_perimeter([transform.c,transform.c+dx,transform.c+dx,transform.c],[y1,y1,y2,y2]);out.append(abs(area)/1e6)
 return np.asarray(out)

def district_month(path:Path, geometry:dict):
 with rasterio.open(path) as ds:
  if ds.crs.to_epsg()!=4326 or ds.count!=1 or ds.dtypes[0]!='uint8': raise ValueError(f'Unexpected monthly raster metadata: {path.name}')
  b=shape(geometry).bounds; win=from_bounds(*b,transform=ds.transform).round_offsets().round_lengths(); win=win.intersection(rasterio.windows.Window(0,0,ds.width,ds.height))
  data=ds.read(1,window=win); transform=ds.window_transform(win)
  inside=geometry_mask([geometry],out_shape=data.shape,transform=transform,invert=True,all_touched=False)
  values=data[inside]; water=values==2; valid=(values==1)|water; missing=values==0
  # Reject undocumented class values rather than treating them as water/non-water.
  unknown=~np.isin(values,[0,1,2])
  if unknown.any(): raise ValueError(f'Undocumented monthly class values in {path.name}: {np.unique(values[unknown])}')
  rowareas=np.broadcast_to(pixel_row_areas(transform,data.shape[0])[:,None],data.shape)[inside]
  valid_area=float(rowareas[valid].sum()); water_area=float(rowareas[water].sum()); total=float(rowareas.sum())
  return {'water_km2':water_area,'valid_km2':valid_area,'nonwater_km2':float(rowareas[values==1].sum()),'unobserved_km2':float(rowareas[missing].sum()),'water_pixels':int(water.sum()),'valid_pixels':int(valid.sum()),'missing_pixels':int(missing.sum()),'coverage_percent':round(100*valid_area/total,4) if total else 0.0,'pixel_inclusion':'pixel centre within district polygon (all_touched=False)'}

def import_monthly(db:Session, root:Path, boundary_path:Path):
 files=sorted(root.rglob(f'{MONTHLY_PREFIX}*.tif'))
 if len(files)!=36: raise ValueError(f'Expected 36 monthly files, found {len(files)}')
 regions={r.district:r for r in db.scalars(select(Region).where(Region.region_type=='district')).all()}; expected=('Haveri','Shivamogga','Udupi','Uttara Kannada')
 if set(expected)-regions.keys(): raise ValueError('Target regions missing')
 source=db.scalar(select(DatasetSource).where(DatasetSource.source_identifier==SOURCE_ID))
 if source is None:
  source=DatasetSource(name='JRC Global Surface Water v1.5 monthly history',source_identifier=SOURCE_ID,provider='EC JRC/Google',license=None,version='1.5',access_url='https://global-surface-water.appspot.com/',source_metadata={'reference':'Pekel et al. (2016), Nature 540, 418–422. DOI: 10.1038/nature20584','monthly_classes':{'0':'no observation','1':'valid non-water','2':'detected water'},'scope':'district-level detected water; includes all detected surface water within polygon and is not an inland-freshwater mask.'});db.add(source);db.flush()
 created=unchanged=0; results=[]
 for f in files:
  yyyy,mm=f.stem.removeprefix(MONTHLY_PREFIX).split('_'); obsdate=date(int(yyyy),int(mm),1); checksum=sha256(f)
  for district in expected:
   m=district_month(f,regions[district].geometry_geojson); existing=db.scalar(select(SurfaceWaterObservation).where(SurfaceWaterObservation.source_id==source.id,SurfaceWaterObservation.region_id==regions[district].id,SurfaceWaterObservation.observation_date==obsdate,SurfaceWaterObservation.measurement_type=='district_detected_water_area'))
   fields=dict(source_record_identifier=f'{district}-{yyyy}-{mm}',observation_date=obsdate,period_start=obsdate,period_end=obsdate,measurement_type='district_detected_water_area',value=m['water_km2'],unit='km2',method='Rasterio district window; WGS84 geodesic pixel areas; centre-in-polygon masking.',quality_metadata={**m,'quality_flags':['detected water area within observed pixels; not extrapolated','coastal/marine and estuarine water are not separated without an inland-water mask']},dataset_version='1.5',provenance={'source_filename':f.name,'sha256':checksum,'citation':'Source: EC JRC/Google; Pekel et al. (2016), DOI: 10.1038/nature20584','source_url':'https://global-surface-water.appspot.com/'},is_estimated=False,water_body_id=None,region_id=regions[district].id,geometry_geojson=None)
   if existing is None: db.add(SurfaceWaterObservation(source_id=source.id,**fields));created+=1
   else: unchanged+=1
   results.append({'district':district,'date':str(obsdate),**m})
 db.commit();return {'created':created,'unchanged':unchanged,'results':results}
