# Karnataka groundwater telemetry documentation checklist

The staged six-hour telemetry is not a validated groundwater-depth or elevation series. Obtain and retain all items below before promoting any raw record to `groundwater_observations`.

- [ ] Official dataset landing page and stable download URL.
- [ ] Publisher/owning agency confirmation and dataset contact.
- [ ] Licence and redistribution terms.
- [ ] Exact definition of `Groundwater Level Telemetry 6 Hourly (meter)`.
- [ ] Confirmation whether the value is depth below ground level, elevation, pressure-derived head, or another sensor output.
- [ ] Vertical datum and reference benchmark definition, including whether `RL_MSL` is applicable.
- [ ] Sensor reference point, installation depth, calibration/maintenance notes, and sign convention.
- [ ] Timestamp timezone, daylight-saving convention if applicable, and whether timestamps are local acquisition times or transmission times.
- [ ] Quality flags, missing-value sentinels, correction/revision policy, and validation status.
- [ ] Stable source station identifier suitable for records without coordinates.
- [ ] Confirmation of district assignment method and station-coordinate accuracy.

Until this checklist is resolved, raw records remain staged with `datum_status=unverified` and `timestamp_timezone_status=unverified` and are excluded from public scientifically interpreted groundwater endpoints.
