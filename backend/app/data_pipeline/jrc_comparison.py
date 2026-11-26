"""Common-valid-pixel comparison of original JRC monthly rasters; never resamples."""
from pathlib import Path
import numpy as np,rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds,Window
from shapely.geometry import shape
from app.data_pipeline.jrc_gsw import pixel_row_areas,sha256
VERSION='1-common-valid-pixels'
def compare(geometry:dict,baseline_path:Path,comparison_path:Path,baseline_period:str,comparison_period:str,district_id:str|int|None=None)->dict:
 g=shape(geometry)
 if not g.is_valid:raise ValueError('Invalid district geometry')
 with rasterio.open(baseline_path) as a,rasterio.open(comparison_path) as b:
  attrs=('crs','width','height','transform','bounds')
  if any(getattr(a,x)!=getattr(b,x) for x in attrs) or a.crs.to_epsg()!=4326 or a.count!=1 or b.count!=1:raise ValueError('Incompatible raster grids')
  w=from_bounds(*g.bounds,transform=a.transform).round_offsets().round_lengths().intersection(Window(0,0,a.width,a.height));x=a.read(1,window=w);y=b.read(1,window=w);t=a.window_transform(w);inside=geometry_mask([geometry],out_shape=x.shape,transform=t,invert=True,all_touched=False)
  vals=np.concatenate((x[inside],y[inside]));bad=vals[~np.isin(vals,[0,1,2])]
  if bad.size:raise ValueError(f'Undocumented monthly class values: {np.unique(bad)}')
  area=np.broadcast_to(pixel_row_areas(t,x.shape[0])[:,None],x.shape);total=float(area[inside].sum());va=np.isin(x,[1,2])&inside;vb=np.isin(y,[1,2])&inside;common=va&vb
  def ar(mask):return float(area[mask].sum())
  transitions={'persistent_water':(x==2)&(y==2)&common,'persistent_nonwater':(x==1)&(y==1)&common,'nonwater_to_water':(x==1)&(y==2)&common,'water_to_nonwater':(x==2)&(y==1)&common}
  ta={k:{'pixels':int(v.sum()),'km2':ar(v)} for k,v in transitions.items()};base=ar((x==2)&common);new=ar((y==2)&common);common_area=ar(common);net=new-base
  if common_area and not np.isclose(sum(v['km2'] for v in ta.values()),common_area,rtol=1e-9):raise RuntimeError('Transition conservation failed')
  return {'status':'available' if common_area else 'unavailable_no_common_valid_pixels','district_id':district_id,'baseline_period':baseline_period,'comparison_period':comparison_period,'sources':{'baseline_filename':Path(baseline_path).name,'comparison_filename':Path(comparison_path).name,'baseline_sha256':sha256(Path(baseline_path)),'comparison_sha256':sha256(Path(comparison_path))},'raster':{'crs':str(a.crs),'resolution':[a.transform.a,a.transform.e],'transform':list(a.transform)},'areas_km2':{'district':total,'baseline_valid':ar(va),'comparison_valid':ar(vb),'common_valid':common_area,'excluded_from_common':total-common_area,'baseline_water_common':base,'comparison_water_common':new,'net_water_difference':net},'coverage_percent':{'baseline':100*ar(va)/total if total else None,'comparison':100*ar(vb)/total if total else None,'common':100*common_area/total if total else None},'percentage_difference':net/base*100 if base else None,'transitions':ta,'methodology':{'pixel_area':'WGS84 geodesic pixel polygons','mask':'pixel centre within district polygon (all_touched=False)','common_footprint':'classes 1 or 2 in both periods','processing_version':VERSION,'limitation':'coastal, marine and estuarine water are not separated; transitions are observed classes, not confirmed physical change'}}
