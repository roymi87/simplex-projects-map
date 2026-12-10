# Simplex projects map

A web map of the projects on the monday **Projects Main Board** and its **Archive** board
(list in `BOARDS` at the top of `sync.py`). Each project is drawn
from its AOI boundary and shows its Project General Status, products, the date it
entered as an order and the date it was submitted.

- `sync.py` reads the board, applies the rules below, extracts the boundary polygons
  and writes `site/data/projects.geojson`. It never changes anything on monday.
- `site/index.html` is the map. It reloads the data every 5 minutes while open.
  Its libraries (`site/vendor/`) and the Simplex brand files (`site/simplex-brand/`) are served with the
  page, so only map tiles come from outside (tile.openstreetmap.org, server.arcgisonline.com).
- Project card: products, resolution per ordered product, flight dates (from the flights linked in the
  "Flights" column), order and submission dates, area.

## Simplex brand

The page follows the simplex-brand skill. `site/simplex-brand/` is generated from a simplex-brand
checkout; when the brand changes, run (needs `pip install fonttools brotli`):

```
python tools/update_brand.py
```

Set `BRAND_DIR` at the top of the script (or the `SIMPLEX_BRAND_DIR` environment variable) to the
checkout folder first.
  Filters: order year, status and products (each a checklist with live counts) plus name search.
  Area check: draw a shape on the map or load a file (zipped shapefile, SHP with its PRJ,
  KML, KMZ, GeoJSON; drag and drop works) to list the projects that overlap it, with the
  share of the shape each one covers. The file is read in the browser and is not uploaded anywhere.
- `.github/workflows/sync.yml` runs the sync every hour and publishes `site/`.

## Which projects appear

A project is shown when all of these hold (all configurable at the top of `sync.py`):

1. *New or Exist* is not "Of The Shelf", and the name does not contain "מהמדף".
2. *Project General Status* is not "Flight Pipeline" or "Pending Order".
3. It has an AOI file, and that file holds at least one **polygon** layer
   (zipped or loose shapefile, KML, KMZ, GeoJSON). Lines, points, DWG and RAR are ignored.
   Files named like `TZENZURA` are skipped.
4. It is not a `(copy)` of an item that exists on the board. A copy whose original
   no longer exists is shown once, under the clean name
   (`KEEP_COPY_IF_NO_ORIGINAL = False` drops those too).
5. Two items with the same name and the same order date: only the older one is shown.

Dates: "entered as order" is `תאריך כניסת ההזמנה`, falling back to `Order Date`.
"Submitted" is `תאריך הגשת ההזמנה`, falling back to `DP Delivery Date`.

## Run it on your computer

```
pip install -r requirements.txt
```

Put a monday API token in `monday_token.txt` next to `sync.py` (or in the
`MONDAY_TOKEN` environment variable), then:

```
python sync.py
```

`DRY_RUN` is on by default: it reads the board and prints how many projects pass or
are dropped by each rule, without downloading or writing anything. Set
`DRY_RUN = False` (or `DRY_RUN=0`) for the full sync. The first full run downloads
every AOI (a few minutes); later runs only download new ones.

After a full run:

- `reports/sync_report.csv` lists every board item and why it is shown or dropped.
- `python -m http.server 8000 --directory site` serves the map at http://localhost:8000

Tests: `python tests/test_sync.py`

## Put it online (GitHub Pages)

1. Create a GitHub repository and push this folder to it.
2. Settings > Secrets and variables > Actions > New repository secret:
   name `MONDAY_TOKEN`, value = a monday API token that can read the board.
3. Settings > Pages > Source: **GitHub Actions**.
4. Actions > "Sync projects map" > Run workflow. The map URL appears on the run page.

From then on it updates every hour. To change the frequency edit the `cron` line.

**Who can see it:** a GitHub Pages site is public to anyone who has the URL, even
when the repository is private (the page asks search engines not to index it, which
is not access control). If the map must be limited to company accounts, host `site/`
behind a login instead (for example Cloudflare Pages with Cloudflare Access) and
keep the same sync step.
