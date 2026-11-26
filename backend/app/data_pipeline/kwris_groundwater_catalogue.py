import csv
import hashlib
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import DatasetSource, GroundwaterWellCatalogue, Region

SOURCE_IDENTIFIER = "kwris-four-district-groundwater-well-directory-user-supplied"
DISTRICTS = {"Uttara Kannada", "Shivamogga", "Haveri", "Udupi"}
REQUIRED = {"WellNo", "Location Name", "District", "Taluk", "GP", "Basin", "Sub Basin", "Type", "Lat", "Long", "Logger Id", "Data available Manual", "Data available DWLR", "Source"}
REQUIRED_CORE = {"WellNo", "Location Name", "District", "Type", "Lat", "Long", "Data available Manual", "Data available DWLR"}

def import_kwris_groundwater_wells(db: Session, path: Path) -> dict:
    source = _source(db, path); regions = {r.district:r.id for r in db.scalars(select(Region).where(Region.region_type=="district", Region.state=="Karnataka")).all()}
    created=updated=unchanged=rejected=0; seen=set()
    with path.open(encoding="utf-8-sig",newline="") as file:
        reader=csv.DictReader(file)
        if not reader.fieldnames or not REQUIRED.issubset(reader.fieldnames): raise ValueError(f"Missing columns: {sorted(REQUIRED-set(reader.fieldnames or []))}")
        for number,row in enumerate(reader,start=2):
            try:
                well=row['WellNo'].strip(); district=row['District'].strip(); lat=float(row['Lat']); lon=float(row['Long'])
                if not well or well in seen or district not in DISTRICTS or not(-90<=lat<=90 and -180<=lon<=180): raise ValueError
                if not all(row[x].strip() for x in REQUIRED_CORE): raise ValueError
            except (KeyError,ValueError): rejected+=1;continue
            seen.add(well)
            values={'location_name':row['Location Name'].strip(),'well_type':row['Type'].strip(),'latitude':lat,'longitude':lon,'taluk':row['Taluk'].strip() or None,'gram_panchayat':row['GP'].strip() or None,'basin':row['Basin'].strip() or None,'sub_basin':row['Sub Basin'].strip() or None,'logger_id':row['Logger Id'].strip() or None,'manual_data_availability':row['Data available Manual'].strip() or None,'dwlr_data_availability':row['Data available DWLR'].strip() or None,'region_id':regions[district],'source_id':source.id,'source_metadata':{'source_district':district,'source_row_number':number,'source_field':row['Source'].strip(),'availability_interpretation':'reported period only; not evidence of continuous measurements'}}
            existing=db.scalar(select(GroundwaterWellCatalogue).where(GroundwaterWellCatalogue.well_number==well))
            if existing is None: db.add(GroundwaterWellCatalogue(well_number=well,**values));created+=1
            elif all(getattr(existing,k)==v for k,v in values.items()):unchanged+=1
            else:
                for k,v in values.items():setattr(existing,k,v)
                updated+=1
    db.commit();return {'created':created,'updated':updated,'unchanged':unchanged,'rejected':rejected}

def _source(db:Session,path:Path)->DatasetSource:
    source=db.scalar(select(DatasetSource).where(DatasetSource.source_identifier==SOURCE_IDENTIFIER));metadata={'original_file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_type':'user_supplied_groundwater_well_directory','retrieval_url':'unresolved','extraction_date':'unresolved','license':'unresolved','measurement_data':'not included'}
    if source is None:
        source=DatasetSource(name='KWRIS four-district groundwater well directory (user supplied)',source_identifier=SOURCE_IDENTIFIER,provider='KWRIS / Government of Karnataka Water Resources Department (user-supplied association)',license=None,version=None,access_url=None,source_metadata=metadata);db.add(source);db.flush()
    else:source.source_metadata=metadata
    return source
