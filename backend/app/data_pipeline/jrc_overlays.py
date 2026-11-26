"""Offline, display-only JRC overlays reprojected from EPSG:4326 to EPSG:3857."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np,rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from rasterio.warp import calculate_default_transform,reproject,Resampling
from shapely.geometry import shape
VERSION='2-epsg3857';PRODUCTS={'extent':('extent_70E_20N_v1_5_2024.tif','maximum_water_extent'),'occurrence':('occurrence_70E_20N_v1_5_2024.tif','occurrence'),'recurrence':('recurrence_70E_20N_v1_5_2024.tif','recurrence')}
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1048576),b''):h.update(c)
 return h.hexdigest()
def rgba(a,inside,k):
 o=np.zeros((*a.shape,4),np.uint8)
 if k=='monthly':o[(a==2)&inside]=[19,110,190,220];o[(a==0)&inside]=[130,130,130,125];leg={'2':'detected water','1':'observed non-water (transparent)','0':'no observation (grey)'}
 elif k=='maximum_water_extent':o[(a==1)&inside]=[20,110,190,220];leg={'1':'historically detected water','0':'transparent','255':'no data transparent'}
 else:
  v=(a<=100)&inside;o[v,0]=20;o[v,1]=110;o[v,2]=190;o[v,3]=(40+a[v]*2).clip(40,240);leg={'0-100':'percentage','255':'no data transparent'}
 return o,leg
def generate(root,boundaries,out,max_dim=1600):
 geo=json.loads(Path(boundaries).read_text());out=Path(out);out.mkdir(parents=True,exist_ok=True);items=[];files=[(p,'monthly',p.stem.split('_')[-2]+'-'+p.stem.split('_')[-1]+'-01') for p in sorted(Path(root).rglob('monthlyhistory*.tif'))]+[(Path(root)/f,k,None) for f,k in PRODUCTS.values()]
 for feat in geo['features']:
  name=feat['properties']['district'];rid={'Haveri':1,'Shivamogga':2,'Udupi':3,'Uttara Kannada':4}[name];g=feat['geometry'];b=shape(g).bounds
  for src,k,when in files:
   with rasterio.open(src) as ds:
    w=from_bounds(*b,transform=ds.transform).round_offsets().round_lengths();a=ds.read(1,window=w);st=ds.window_transform(w);im,leg=rgba(a,geometry_mask([g],out_shape=a.shape,transform=st,invert=True),k);l,bt,r,t=rasterio.windows.bounds(w,ds.transform);dt,dw,dh=calculate_default_transform(ds.crs,'EPSG:3857',a.shape[1],a.shape[0],l,bt,r,t);scale=min(1,max_dim/max(dw,dh));dw,dh=max(1,round(dw*scale)),max(1,round(dh*scale));dt,dw,dh=calculate_default_transform(ds.crs,'EPSG:3857',a.shape[1],a.shape[0],l,bt,r,t,dst_width=dw,dst_height=dh);dst=np.zeros((dh,dw,4),np.uint8)
    for i in range(4):reproject(im[:,:,i],dst[:,:,i],src_transform=st,src_crs=ds.crs,dst_transform=dt,dst_crs='EPSG:3857',resampling=Resampling.nearest)
    fn=f'{rid}_{k}_{when or "summary"}.png';Image.fromarray(dst).save(out/fn);x0,y0=dt*(0,dh);x1,y1=dt*(dw,0);tr=Transformer.from_crs(3857,4326,always_xy=True);lon0,lat0=tr.transform(x0,y0);lon1,lat1=tr.transform(x1,y1);items.append({'asset_id':fn[:-4],'region_id':rid,'region_name':name,'product':k,'observation_date':when,'path':fn,'url':'/surface-water-assets/'+fn,'geographic_bounds':[[lat0,lon0],[lat1,lon1]],'projected_bounds':[x0,y0,x1,y1],'source_crs':'EPSG:4326','display_crs':'EPSG:3857','dimensions':[dw,dh],'resampling':'nearest','source_filename':src.name,'source_sha256':digest(src),'legend':leg,'missing_data_treatment':'transparent except monthly class 0 grey','attribution':'EC JRC/Google','processing_version':VERSION})
 (out/'manifest.json').write_text(json.dumps({'generated_at':datetime.now(timezone.utc).isoformat(),'assets':items},indent=2));return {'assets':items}
