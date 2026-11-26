import csv,hashlib,json
from pathlib import Path
import xarray as xr
from sqlalchemy import select
from app.models.entities import RainfallObservation,SurfaceWaterObservation,Region
def main(db,root,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);files=[]
 for p in sorted(Path(root).glob('*.nc')):
  h=hashlib.sha256(p.read_bytes()).hexdigest()
  with xr.open_dataset(p,engine='h5netcdf') as d:
   v=d['precip'];files.append({'filename':p.name,'bytes':p.stat().st_size,'sha256':h,'variable':'precip','units':v.attrs.get('units'),'time_step':v.attrs.get('time_step'),'times':[str(x)[:10] for x in d.time.values],'resolution':[float(abs(d.latitude.values[1]-d.latitude.values[0])),float(abs(d.longitude.values[1]-d.longitude.values[0]))],'fill_value':str(v.encoding.get('_FillValue')),'crs':'latitude/longitude degrees_north/degrees_east','status':'readable'})
 (out/'chirps_monthly_validation.json').write_text(json.dumps({'files':files},indent=2))
 rs={x.id:x.name for x in db.scalars(select(Region)).all()};monthly=db.scalars(select(RainfallObservation).where(RainfallObservation.measurement_type=='monthly_precipitation')).all();annual=db.scalars(select(RainfallObservation).where(RainfallObservation.measurement_type=='annual_precipitation')).all();jrc=db.scalars(select(SurfaceWaterObservation).where(SurfaceWaterObservation.measurement_type=='district_detected_water_area')).all();rows=[]
 for r in rs:
  for y in range(2021,2026):
   ms=[x for x in monthly if x.region_id==r and x.observation_date.year==y];a=next((x for x in annual if x.region_id==r and x.observation_date.year==y),None);s=sum(x.value for x in ms);rows.append({'region_id':r,'district':rs[r],'year':y,'valid_months':len(ms),'monthly_total':s if len(ms)==12 else None,'annual_value':a.value if a else None,'absolute_difference':abs(s-a.value) if len(ms)==12 and a else None,'relative_difference_percent':abs(s-a.value)/a.value*100 if len(ms)==12 and a and a.value else None,'status':'complete' if len(ms)==12 and a else 'limited'})
 for stem,data in [('chirps_annual_monthly_consistency',rows)]:
  (out/(stem+'.json')).write_text(json.dumps(data,indent=2,default=str));
  with (out/(stem+'.csv')).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
 align=[]
 for r in monthly:
  s=next((x for x in jrc if x.region_id==r.region_id and x.observation_date==r.observation_date),None)
  if s:align.append({'region_id':r.region_id,'district':rs[r.region_id],'month':str(r.observation_date),'rainfall_mm_month':r.value,'rainfall_coverage':r.quality_metadata['valid_cell_coverage_percent'],'jrc_water_km2':s.value,'jrc_coverage':s.quality_metadata['coverage_percent'],'status':'calendar_month_matched'})
 (out/'rainfall_jrc_alignment.json').write_text(json.dumps(align,indent=2));
 with (out/'rainfall_jrc_alignment.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=align[0]);w.writeheader();w.writerows(align)
 return files,rows,align
