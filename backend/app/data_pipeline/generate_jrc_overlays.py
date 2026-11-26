from pathlib import Path
from app.data_pipeline.jrc_overlays import generate
root=Path('../data/raw/surface_water/jrc_gsw_v15');out=Path('../data/generated/jrc_overlays');r=generate(root,Path('../data/raw/boundaries/jalsetu_four_district_boundaries.geojson'),out);print(len(r['assets']))