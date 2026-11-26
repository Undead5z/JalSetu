# Data governance

No environmental data is included in this repository. Candidate sources (Sentinel, JRC Global Surface Water, CGWB/India-WRIS, and CHIRPS) must be reviewed before ingestion for licence, India coverage, temporal coverage, units, processing method, and version.

Each import must create a `DatasetSource` and `DataImportJob` record. Observation records retain their source identifier, original date/period, geographic reference, value/unit, method, quality metadata, dataset version, and provenance. Estimated or modelled values must be explicitly identified and are never silently combined with observed measurements.

Store source manifests in `data/manifests/`; do not commit restricted raw data. Cross-source comparisons must only be produced after compatible geography, season/time window, units, and quality constraints are evaluated.
