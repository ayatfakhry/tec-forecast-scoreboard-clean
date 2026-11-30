# Test fixtures

| File | What it is | Source |
| --- | --- | --- |
| `igrg3380.10i.gz`, `igrg3390.10i.gz` | IGS rapid combined global ionosphere maps for 4 and 5 December 2010 (IONEX 1.0, 13 two-hourly maps, 2.5 x 5 degree grid, with RMS maps). Gzipped, otherwise unchanged. | Test data of RTKLIB (`test/data/sp3/`), https://github.com/tomojitakasu/RTKLIB. The maps are IGS products (open). |
| `brdc1180_8sats.21n` | GPS broadcast navigation file for 28 April 2021 (RINEX 2), cut to eight satellites; the header carries the Klobuchar `ION ALPHA` / `ION BETA` coefficients. | IGS merged broadcast file `brdc1180.21n`, as shipped in the test data of gnss_lib_py (MIT), https://github.com/Stanford-NavLab/gnss_lib_py. |
