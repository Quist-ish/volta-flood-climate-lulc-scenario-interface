> Public review candidate: the following source-derived materials are described for provenance, not as a claim that all are distributed here. New datasets/figure assets are deferred; see DEFERRED_DATA_INVENTORY.csv. The existing CAP500 and climatology archives remain public.

# Source data, provenance and licence boundaries

The manuscript's Table 1 and Supplementary Table S1 identify the study datasets and their analytical roles. This repository contains selected derived data, cell-level products, analysis tables, notebooks and archived outputs; it does not redistribute every raw provider dataset. The code licence does not apply to third-party data or derivatives that remain governed by source-provider terms.

| Dataset/product | Role in the manuscript | Provenance / release control |
|---|---|---|
| GRDC Major River Basins (2020) | Locked basin geometry and area weights | Retain GRDC citation and any required HydroSHEDS acknowledgement; confirm terms for the exact local geometry derivative. |
| CHIRPS v2 | Historical rainfall predictors and 1985–2014 reference; post-baseline transfer check | Obtain from the Climate Hazards Center and cite Funk et al. (2015); preserve exact product version. |
| ERA5-Land | Independent historical temperature evaluation | Obtain from Copernicus/ECMWF under applicable terms; cite Muñoz-Sabater et al. (2021). |
| CRU TS v4.09 | Auxiliary climate-model screening | Obtain from the Climatic Research Unit under provider terms; do not substitute another release without documenting it. |
| NEX-GDDP-CMIP6 v2.0 | Future climate forcing and derived indices | Cite NASA/ORNL DAAC and the exact v2.0 product; confirm current reuse terms. |
| Global Flood Database v1.4 | Historical event inundation and cell-year labels | The older project inventory records the Earth Engine catalogue asset as CC BY-NC 4.0. Preserve attribution and non-commercial restrictions; confirm that each included derived event/label file may be redistributed. |
| JRC Global Surface Water | Permanent-water mask | Cite Pekel et al. (2016) and applicable JRC terms. |
| MERIT Hydro | HAND, elevation, upstream area and slope context | Cite Yamazaki et al. (2019); verify product terms for any redistributed derivatives. |
| MODIS MCD12Q1 v061 | Historical LULC fractions and 2015 baseline | Cite NASA LP DAAC product/version; retain NASA EOSDIS data-use/citation guidance. |
| Hou et al. SSP-linked LULC | Future LULC change and Direct-Hou sensitivity | The older inventory records the Figshare product as CC BY 4.0; verify the exact version and preserve attribution. |
| WorldPop 2020 | Fixed-current exposure | Verify the licence for the exact WorldPop product/version and any derived population table. |
| DAHITI Lake Volta | Reservoir-level context, 2015–2025 | Cite Schwatke et al. (2015) and follow DAHITI access/reuse terms. |
| UNOSAT Sentinel-1 2023 | Independent local observed-event case check | Cite the exact UNOSAT product and comply with UNOSAT terms. |
| PERSIANN-CDR | Replicate rainfall indices and NEX extreme-rainfall comparison | Cite Ashouri et al. (2015) and product terms. |
| Copernicus GLO-90 | Independent basin delineation and terrain checks | Cite the Copernicus DEM product and applicable terms. |
| ESA WorldCover 2020 | Replicate land-cover product and open-water class | Cite the exact WorldCover release and licence. |
| ARCO-ERA5 / ERA5 and WAM-2layers v3 | Atmospheric moisture-tracking inputs and outputs | Cite Hersbach et al. (2020), Carver and Merose (2023), and Kalverla et al. (2025); respect the underlying ERA5 terms. |

## Included source-derived files

The Paper A/B subprojects include selected GFD-derived labels and event summaries, geospatial GeoPackages, climate-index tables, ESM land-cover NetCDF files, and WAM-2layers NetCDF outputs. These are not covered automatically by the MIT code licence. The authors must confirm redistribution rights for every included `.csv`, `.gpkg`, `.nc`, raster-derived and other source-derived file before making the repository public.

## Licence rules

1. `LICENSE-CODE.txt` applies only to original code/documentation for which the authors hold the relevant rights.
2. It does not override third-party dataset terms.
3. Do not redistribute any raw or derived source data if the exact provider licence prohibits it or imposes conditions not met by the repository.
4. Preserve dataset citations, product versions, temporal/spatial coverage and processing notes.
5. If a source file cannot be redistributed, remove it from the public GitHub repository and provide its official provider URL, exact product/version, access procedure and a script to reconstruct the derived input where possible.
6. In particular, verify the Global Flood Database non-commercial condition and the exact terms for Hou, WorldPop, GRDC geometry, Copernicus, ESA WorldCover and ARCO-ERA5 derivatives before public upload.
