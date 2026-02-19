#!/usr/bin/python3
#
#Copyright (c) 2024 Timothy Parys
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import math
import os
import argparse
from pathlib import Path
from urllib.request import urlopen
import sqlite3
from multiprocessing import Pool

default_url = 'http://t2.openseamap.org/tile/{z}/{x}/{y}.png'

parser = argparse.ArgumentParser(
    prog="mbtile_offline",
    description="Export tileserver data as .mbtiles file"
    )
parser.add_argument('--url', action='store', default=default_url,
                    help=f'Tileserver URL (Default ${default_url})')
parser.add_argument('--data-fmt', action='store', default=None,
                    help=f'Tileserver Data Format (Default: from URL)')
parser.add_argument('--cache', action='store', default='cache',
                    help=f'Specify cache location (Default ./cache)')
parser.add_argument('--parallel', action='store', type=int, default=1,
                    help=f'Specify download parallelism (Default disabled)')
parser.add_argument('--out', action='store', default='output.mbtiles',
                    help='Output .mbtiles file (default output.mbtiles)')
parser.add_argument('--min-zoom', action='store', type=int, default=0,
                    help='Min zoom level (default 0)')
parser.add_argument('--max-zoom', action='store', type=int, default=6,
                    help='Max zoom level (default 6)')
parser.add_argument('--min-lat', action='store', type=float, default=-85,
                    help="Min Latitude for Bounding Box (default min)")
parser.add_argument('--max-lat', action='store', type=float, default=85,
                    help="Max Latitude for Bounding Box (default max")
parser.add_argument('--min-lon', action='store', type=float, default=-180,
                    help="Min Longitude for Bounding Box (default min")
parser.add_argument('--max-lon', action='store', type=float, default=180,
                    help="Min Longitude for Bounding Box (default max)")

class tileserver:

    def __init__(self, args):
        self.args = args

    # Fetch tile from cache
    def get_tile_data(self, index):

        url = self.index_to_url(index)
        tile_path = self.url_to_path(url)

        with open(tile_path, 'rb') as handle:
            return handle.read()

    # Fetch missing files (single threaded)
    def fetch_tiles(self):

        if self.args.parallel > 1:

            # Create worker pool to download in parallel
            with Pool(self.args.parallel) as p:
                for x in p.imap_unordered(self.fetch_tile, self.iterate_indecies(), 10):
                    pass

        else:

            # Download single threaded
            for index in self.iterate_indecies():
                self.fetch_tile(index)

    # Fetch a single tile
    def fetch_tile(self, index):

        #print('Called fetch_tile')

        url = self.index_to_url(index)
        tile_path = self.url_to_path(url)

        # No work remaining if it exists already
        if os.path.exists(tile_path):
            print(f'CACHE - {tile_path}')
            return

        # Get data from URL
        with urlopen(url) as response:
            data = response.read()

        # Ensure parent directory exists
        parent_path = os.path.dirname(tile_path)
        Path(parent_path).mkdir(parents=True, exist_ok=True)

        # Dump output data
        with open(tile_path, 'wb') as handle:
            handle.write(data)
        print(f'FETCH - {tile_path}')

    # Convert url to local filesystem path
    def url_to_path(self, url):
        return self.args.cache + '/' + url.split('//')[-1]

    # Convert index, an (x, y, z) tuple into a URL
    def index_to_url(self, index):
        x, y, z = index
        url = self.args.url
        url = url.replace("{x}", str(x))
        url = url.replace("{y}", str(y))
        url = url.replace("{z}", str(z))
        return url

    def deg_to_tile(self, lat, lon, zoom):

        # Number of X/Y tiles at this zoom level
        n = int(2.0 ** zoom)

        # Horizontal coordinate is linear
        xtile = int((lon + 180.0) / 360.0 * n)

        # Vertical coordinate warps with latitude
        lat_rad = math.radians(lat)
        ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)

        # Ensure values stay between 0 and n-1
        xtile = max(min(xtile, n-1), 0)
        ytile = max(min(ytile, n-1), 0)

        return (xtile, ytile)

    # Generator to iterate over all tile indecies in bounding box/zooms
    def iterate_indecies(self):

        for z in range(self.args.min_zoom, self.args.max_zoom + 1):

            # Compute tile coordinates at this zoom
            c1 = self.deg_to_tile(self.args.min_lat, self.args.min_lon, z)
            c2 = self.deg_to_tile(self.args.max_lat, self.args.max_lon, z)

            # Min/max X/Y coordinates for edges of BBOX
            xmin = min(c1[0], c2[0])
            xmax = max(c1[0], c2[0])
            ymin = min(c1[1], c2[1])
            ymax = max(c1[1], c2[1])

            # Yield al combinations
            for y in range(ymin, ymax + 1):
                for x in range(xmin, xmax + 1):
                    yield (x, y, z)

# App startup, args    
args = parser.parse_args()

# Determine data format if not already specified
if args.data_fmt is None:
    args.data_fmt = args.url.split('/')[-1].split('.')[-1]

# Start up tileserver to cache our files
ts = tileserver(args)
ts.fetch_tiles()

# Init empty new mbtiles file
print(args.out)
if os.path.exists(args.out):
    os.remove(args.out)
db = sqlite3.connect(args.out)

# Initial schema
cur = db.cursor()
cur.execute('CREATE TABLE metadata (name text, value text);')
cur.execute('CREATE TABLE tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob);')
cur.execute('CREATE UNIQUE INDEX tile_index on tiles (zoom_level, tile_column, tile_row);')

# Insert metadata
sql = 'INSERT into metadata(name, value) values(?, ?)'
cur.execute(sql, ('name', os.path.basename(args.out)))
cur.execute(sql, ('format', args.data_fmt))
cur.execute(sql, ('bounds', f'{args.min_lon},{args.min_lat},{args.max_lon},{args.max_lat}]'))
cur.execute(sql, ('minzoom', f'{args.min_zoom}'))
cur.execute(sql, ('maxzoom', f'{args.max_zoom}'))
db.commit()

# Try to put some data in ...
for index in ts.iterate_indecies():

    # Query tile
    data = ts.get_tile_data(index)

    # Split x, y, z coords
    x, y, z = index

    # Tileserver uses Google / XYZ coordinates from top left,
    # MBTiles uses WMS coordinates from bottom left
    n = int(2.0 ** z)
    y = n - y - 1

    sql = 'INSERT into tiles (zoom_level, tile_column, tile_row, tile_data) values(?, ?, ?, ?)'
    cur.execute(sql, (z, x, y, data))

db.commit()
