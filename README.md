# tileserver2mbtiles

A simple tool to generate MBTiles files from public WMS tile servers.

## Example Usage

Download the first 3 zoom levels from OpenSeaMap:

```
~ $ ./tileserver2mbtiles.py \
  --url http://t2.openseamap.org/tile/{z}/{x}/{y}.png \
  --max-zoom 2 \
  --out out.mbtiles
CACHE - cache/t2.openseamap.org/tile/0/0/0.png
CACHE - cache/t2.openseamap.org/tile/1/0/0.png
CACHE - cache/t2.openseamap.org/tile/1/1/0.png
  ... snip ...
CACHE - cache/t2.openseamap.org/tile/2/1/3.png
CACHE - cache/t2.openseamap.org/tile/2/2/3.png
CACHE - cache/t2.openseamap.org/tile/2/3/3.png
test.mbtiles
~ $ ls -l out.mbtiles
-rw-r--r-- 1 user user 118784 Feb 18 19:48 out.mbtiles
```

Download the first 4 levels from USGS:

```
~ $ ./tileserver2mbtiles.py \
  --url https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x} \
  --data-fmt jpg \
  --max-zoom 3 \
  --out out.mbtiles
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/0/0/0
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/1/0/0
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/1/0/1
  ... snip ...
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/3/7/5
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/3/7/6
CACHE - cache/basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/3/7/7
out.mbtiles
.mbtiles
~ $ ls -l out.mbtiles
-rw-r--r-- 1 tim tim 1748992 Feb 18 19:51 out.mbtiles
```