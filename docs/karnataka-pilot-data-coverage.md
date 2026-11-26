# Karnataka pilot data-coverage decision record

## Status: no pilot selected; no observation records imported

A Karnataka pilot must not be selected until all three streams can be linked to authoritative, machine-readable records with compatible geography and periods. This repository contains **no raw environmental observations** and the database must remain empty until that review is complete.

## Source review performed

| Stream | Source reviewed | Availability / licence | Pipeline status |
| --- | --- | --- | --- |
| Surface water | [JRC Global Surface Water download](https://global-surface-water.appspot.com/download) | Global 10° tiles; 1984–2024 long-term products; Copernicus data is described as free of charge without restriction of use with attribution. History coverage differs by product. | Adapter ready; Karnataka tile and approved zonal method not acquired. |
| Rainfall | [CHIRPS v2](https://www.chc.ucsb.edu/data/chirps) | Quasi-global 0.05° grid, 1981 to near-present; official page states a public-domain/CC0 waiver. It is a gridded satellite-and-station estimate. | Adapter ready; no pilot polygon/zonal extraction file acquired. |
| Groundwater | [NWDP catalogue](https://nwdp.nwic.gov.in/dataset/) / CGWB | Search results identify a Karnataka telemetry catalogue, but its export endpoint, licence, station coordinates, unit/datum, coverage, and observation export could not be retrieved in this environment. | **Blocked.** No record or pilot selection is permitted. |

## Why no district was chosen

JRC and CHIRPS have India/Karnataka coverage in principle, but that is insufficient: the requested pilot also requires verified groundwater stations and observations. The CGWB/NWIC export could not be verified, so selecting a district such as Bengaluru, Mysuru, or any other area would be an unsupported assumption.

## Required next evidence before ingestion

1. Download/export a CGWB/NWIC Karnataka station dataset and associated observations from an authoritative endpoint.
2. Record licence, dataset version, units, vertical datum, station coordinates, source URL, retrieval time, and any quality flags in the manifest.
3. Identify a district/watershed where at least one approved station and relevant surface-water features overlap a documented region polygon.
4. Acquire the relevant JRC data and document the product/version and spatial aggregation method.
5. Produce a CHIRPS extraction for the same polygon and period, with `mm` units and an explicit aggregation method.
6. Place original files in `data/raw/`, create/approve manifests, then run the pipeline CLI.

## References

- JRC Global Surface Water Data Access and Data Users Guide, reviewed through the official download page.
- Climate Hazards Center, CHIRPS v2 official data page, reviewed through the official page.
- CGWB/NWIC and National Water Data Portal search/catalogue results; access/export verification remains outstanding.
