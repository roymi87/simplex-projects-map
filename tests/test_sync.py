"""
Tests for sync.py. Run from the project folder:  python tests/test_sync.py
Boundary coordinates below are taken from real AOI files on the board.
"""
import io
import json
import os
import sys
import tempfile
import zipfile

import shapefile  # pip install pyshp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sync

ITM_PRJ = ('PROJCS["Israel_TM_Grid",GEOGCS["GCS_Israel",DATUM["D_Israel",SPHEROID["GRS_1980",6378137.0,298.257222101]],'
           'PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
           'PARAMETER["False_Easting",219529.584],PARAMETER["False_Northing",626907.39],'
           'PARAMETER["Central_Meridian",35.2045169444444],PARAMETER["Scale_Factor",1.0000067],'
           'PARAMETER["Latitude_Of_Origin",31.7343936111111],UNIT["Meter",1.0]]')
WORLD_MERCATOR_PRJ = ('PROJCS["WGS_84_World_Mercator",GEOGCS["GCS_WGS_1984",DATUM["D_WGS84",SPHEROID["WGS84",6378137,298.257223563]],'
                      'PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]],PROJECTION["Mercator"],'
                      'PARAMETER["central_meridian",0],PARAMETER["scale_factor",1],PARAMETER["false_easting",0],'
                      'PARAMETER["false_northing",0],UNIT["Meter",1]]')

CASSINI_PRJ = ('PROJCS["Cassini_Soldner",GEOGCS["GCS_PALESTINE_1923",DATUM["D_PALESTINE_1923",SPHEROID["Clarke_1880_Benoit",6378300.789,293.4663155389802]],'
               'PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]],PROJECTION["Cassini"],PARAMETER["central_meridian",35.2120805556],'
               'PARAMETER["latitude_of_center",31.7340972222],PARAMETER["false_easting",170251.55],PARAMETER["false_northing",126867.91],'
               'UNIT["Meter",1],PARAMETER["scale_factor",1.0]]')
K_KARA_CASSINI = [(152584, 210480), (152584, 214198), (156770, 214198), (156770, 210480), (152584, 210480)]
K_ONO = [(184721, 663150), (184742, 663282), (184952, 663578), (185958, 663829), (187660, 664236),
         (187587, 663455), (187720, 661698), (187557, 660018), (186935, 660123), (184721, 663150)]
HAIFA = [(207160, 749662), (207054, 748421), (207773, 747515), (206891, 745962), (205947, 745130), (206393, 742836),
         (204695, 743509), (203214, 743328), (202849, 742062), (201780, 741510), (202745, 741344), (202024, 740713),
         (199695, 740493), (198205, 741294), (197177, 742060), (196464, 743365), (198635, 749111), (199427, 748504),
         (202506, 746985), (204052, 747490), (207160, 749662)]
USFIA = [(208439, 733497), (208062, 732845), (207009, 733539), (205146, 734456), (204352, 735249), (205236, 734991),
         (206168, 735337), (205176, 735452), (204389, 735646), (204927, 736882), (204181, 737571), (204305, 738138),
         (205863, 737507), (206803, 736314), (207917, 735779), (208315, 734779), (208439, 733497)]
RISHON_BOX = [(185874, 657505), (185874, 649684), (172582, 649684), (172582, 657505), (185874, 657505)]
TZENZURA = [(188647, 672804), (188630, 672866), (188651, 672870), (188668, 672808), (188647, 672804)]
HOD_HASHARON_MERC = [(3881785, 3758020), (3882068, 3759461), (3882054, 3761954), (3884700, 3763227), (3888024, 3761622),
                     (3886281, 3759302), (3884849, 3760762), (3884354, 3758683), (3885623, 3758245), (3883687, 3756761),
                     (3881785, 3758020)]
URBINO_KML = """<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>
<Placemark><name>a</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
12.69151,43.70165,0 12.68795,43.6952,0 12.69215,43.69095,0 12.70722,43.68648,0 12.71138,43.69489,0 12.69151,43.70165,0
</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
<Placemark><name>b</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
12.6096,43.75383,0 12.61114,43.71067,0 12.65741,43.71612,0 12.65698,43.75488,0 12.6096,43.75383,0
</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
<Placemark><name>path</name><LineString><coordinates>12.6,43.7,0 12.7,43.8,0</coordinates></LineString></Placemark>
<Placemark><name>pt</name><Point><coordinates>12.6,43.7,0</coordinates></Point></Placemark>
</Document></kml>""".encode("utf-8")


def shp_parts(rings, shape_type=shapefile.POLYGON, lines=False):
    shp, shx, dbf = io.BytesIO(), io.BytesIO(), io.BytesIO()
    w = shapefile.Writer(shp=shp, shx=shx, dbf=dbf, shapeType=shape_type)
    w.field("ID", "N")
    for n, ring in enumerate(rings):
        if lines:
            w.line([ring])
        elif shape_type == shapefile.POLYGONZ:
            w.polyz([[(x, y, 12.5) for x, y in ring]])
        else:
            w.poly([ring])
        w.record(n)
    w.close()
    return shp.getvalue(), shx.getvalue(), dbf.getvalue()


def shp_zip(stem, rings, prj=ITM_PRJ, folder="", **kw):
    shp, shx, dbf = shp_parts(rings, **kw)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(folder + stem + ".shp", shp)
        z.writestr(folder + stem + ".shx", shx)
        z.writestr(folder + stem + ".dbf", dbf)
        if prj:
            z.writestr(folder + stem + ".prj", prj)
        z.writestr(folder + stem + ".cpg", "UTF-8")
    return buf.getvalue()


def centroid(geoms):
    g = sync.unary_union(geoms).centroid
    return round(g.x, 3), round(g.y, 3)


def near(a, b, tol=0.02):
    return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol


def test_parsers():
    g, notes = sync.read_aoi_files([{"name": "k_ono_3d.zip", "data": shp_zip("k_ono_3d", [K_ONO])}])
    assert len(g) == 1 and not notes and near(centroid(g), (34.86, 32.05)), (centroid(g), notes)

    # exact check of the ITM datum shift against EPSG:2039 (a known ITM point)
    tr = sync.Transformer.from_crs(2039, 4326, always_xy=True)
    lon, lat = tr.transform(184721, 663150)
    assert abs(g[0].exterior.coords[0][0] - lon) < 1e-7 and abs(g[0].exterior.coords[0][1] - lat) < 1e-7

    g, notes = sync.read_aoi_files([{"name": "gv_haifa_2023_plt.zip",
                                     "data": shp_zip("gv_haifa_2023_plt", [HAIFA], shape_type=shapefile.POLYGONZ)}])
    assert len(g) == 1 and not g[0].has_z and near(centroid(g), (35.0, 32.79), 0.03), centroid(g)

    g, _ = sync.read_aoi_files([{"name": "RISHON.zip", "data": shp_zip("taza_border", [RISHON_BOX], folder="RISHON_ORTHO/")}])
    assert len(g) == 1 and near(centroid(g), (34.78, 31.96), 0.03), centroid(g)

    g, _ = sync.read_aoi_files([{"name": "AOI_HOD_HASHARON.zip", "data": shp_zip("hh", [HOD_HASHARON_MERC], prj=WORLD_MERCATOR_PRJ)}])
    assert len(g) == 1 and near(centroid(g), (34.9, 32.15), 0.03), centroid(g)

    # old Israeli grid (Palestine 1923 Cassini), as in k_kara3d.zip on the board: must land in Kafr Qara,
    # not 1,000 km south (the EPSG:28193 look-alike)
    g, _ = sync.read_aoi_files([{"name": "k_kara3d.zip", "data": shp_zip("k_kara3d", [K_KARA_CASSINI], prj=CASSINI_PRJ)}])
    assert len(g) == 1 and near(centroid(g), (35.047, 32.505), 0.01), centroid(g)
    g, _ = sync.read_aoi_files([{"name": "noprj_cassini.zip", "data": shp_zip("k_kara3d", [K_KARA_CASSINI], prj=None)}])
    assert len(g) == 1 and near(centroid(g), (35.047, 32.505), 0.01), centroid(g)
    plus_million = [(x, y + 1000000) for x, y in K_KARA_CASSINI]
    g, _ = sync.read_aoi_files([{"name": "plus_million.zip", "data": shp_zip("k", [plus_million], prj=CASSINI_PRJ.replace("126867.91", "1126867.91"))}])
    assert len(g) == 1 and near(centroid(g), (35.047, 32.505), 0.01), centroid(g)
    assert not sync.in_known_area({"type": "Point", "coordinates": [35.06, 23.48]}) and sync.in_known_area({"type": "Point", "coordinates": [35.05, 32.5]})

    g, _ = sync.read_aoi_files([{"name": "noprj.zip", "data": shp_zip("usfia", [USFIA], prj=None)}])
    assert len(g) == 1 and near(centroid(g), (35.06, 32.72), 0.03), centroid(g)

    g, notes = sync.read_aoi_files([{"name": "HOD_HASHARON_TZENZURA.zip", "data": shp_zip("TZENZURA", [TZENZURA])}])
    assert g == [] and "skipped by name" in notes[0]

    g, notes = sync.read_aoi_files([{"name": "lines.zip", "data": shp_zip("strips", [K_ONO], shape_type=shapefile.POLYLINE, lines=True)}])
    assert g == [] and "not a polygon layer (lines)" in notes[0], notes

    # zero-padded .shp/.shx (as in K_ONO_3D_2024.zip on the board): the broken index must not lose the layer
    shp, shx, dbf = shp_parts([K_ONO])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("K_ONO_3D_2024.shp", shp + b"\0" * (10240 - len(shp)))
        z.writestr("K_ONO_3D_2024.shx", shx + b"\0" * (10240 - len(shx)))
        z.writestr("K_ONO_3D_2024.prj", ITM_PRJ)
    g, notes = sync.read_aoi_files([{"name": "K_ONO_3D_2024.zip", "data": buf.getvalue()}])
    assert len(g) == 1 and not notes and near(centroid(g), (34.86, 32.05)), notes

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("a.gdb/a00000001.gdbtable", b"x")
        z.writestr("readme.txt", b"x")
    g, notes = sync.read_aoi_files([{"name": "Binyamin.zip", "data": buf.getvalue()}])
    assert g == [] and "holds: .gdbtable, .txt" in notes[0], notes

    g, _ = sync.read_aoi_files([{"name": "Urbino.kml", "data": URBINO_KML}])
    assert len(g) == 2 and near(centroid(g), (12.65, 43.72), 0.05), centroid(g)

    kmz = io.BytesIO()
    with zipfile.ZipFile(kmz, "w") as z:
        z.writestr("doc.kml", URBINO_KML)
    g, _ = sync.read_aoi_files([{"name": "Urbino.kmz", "data": kmz.getvalue()}])
    assert len(g) == 2

    points = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": [12.6, 43.7]}}]}
    g, _ = sync.read_aoi_files([{"name": "10pti_Urbino.geojson", "data": json.dumps(points).encode()}])
    assert g == [], "control points are not boundaries"

    itm_geojson = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": {"type": "Polygon", "coordinates": [[list(p) for p in K_ONO]]}}]}
    g, _ = sync.read_aoi_files([{"name": "elkana.geojson", "data": json.dumps(itm_geojson).encode()}])
    assert len(g) == 1 and near(centroid(g), (34.86, 32.05)), centroid(g)

    shp, shx, dbf = shp_parts([USFIA])
    loose = [{"name": "USFIA.shp", "data": shp}, {"name": "USFIA.shx", "data": shx}, {"name": "USFIA.dbf", "data": dbf},
             {"name": "USFIA.prj", "data": ITM_PRJ.encode()}, {"name": "USFIA.cpg", "data": b"UTF-8"}]
    g, notes = sync.read_aoi_files(loose)
    assert len(g) == 1 and not notes, notes

    g, notes = sync.read_aoi_files([{"name": "plan.dwg", "data": b"AC1027"}, {"name": "bad.zip", "data": b"not a zip"}])
    assert g == [] and len(notes) == 2, notes

    two = sync.read_aoi_files([{"name": "a.zip", "data": shp_zip("k", [K_ONO])}, {"name": "b.zip", "data": shp_zip("r", [RISHON_BOX])}])[0]
    geometry, area = sync.build_boundary(two)
    assert geometry["type"] == "MultiPolygon" and 110 < area < 125, (geometry["type"], area)
    print("parsers OK")


def item(id_, name, status="Data Processing", shelf="New Flight", order="2026-01-10", files=("1",), created=None):
    return {"id": str(id_), "name": name, "created": created or "2026-01-%02dT00:00:00Z" % (id_ % 28 + 1),
            "status": status, "new_or_exist": shelf, "products": ["3D"], "extra": [], "order": order,
            "submitted": "", "files": [{"id": "%s%s" % (id_, f), "name": "aoi.zip"} for f in files]}


def test_rules():
    items = [
        item(1, "נתניה 2026"),
        item(2, "נתניה 2026 (copy)"),                                    # original exists -> dropped
        item(3, "גבעת זאב 2025 (copy)"),                                 # no original -> shown once
        item(4, "גבעת זאב 2025 (copy) (copy)"),                          # second orphan copy -> duplicate
        item(5, "חולון", status="Flight Pipeline"),
        item(6, "אורתופוטו מהמדף לב השרון"),
        item(7, "רעננה", shelf="Of The Shelf"),
        item(8, "עכו", files=()),
        item(9, "צפת 2026", created="2026-02-01T00:00:00Z"),
        item(10, "צפת 2026", created="2026-02-02T00:00:00Z"),            # same name + date -> duplicate
        item(11, "צפת 2026", order="2026-06-01"),                        # same name, other date -> shown
        item(12, "חיפה", status="Ready to Delivery"),
        item(13, "מודיעין", status="Flight Pipeline"),
        item(14, "מודיעין (copy)"),                                      # original exists (in flight) -> dropped
    ]
    shown, dropped = sync.select_projects(items)
    assert sorted(int(p["id"]) for p in shown) == [1, 3, 9, 11, 12], sorted(int(p["id"]) for p in shown)
    assert dropped["2"] == "copy" and dropped["14"] == "copy" and dropped["4"] == "duplicate name + date"
    assert dropped["5"] == "status: Flight Pipeline" and dropped["6"] == dropped["7"] == "off the shelf"
    assert dropped["8"] == "no AOI file" and dropped["10"] == "duplicate name + date"
    assert sync.base_name("גבעת זאב 2025 (copy) (copy)") == "גבעת זאב 2025"

    sync.KEEP_COPY_IF_NO_ORIGINAL = False
    shown, _ = sync.select_projects(items)
    assert sorted(int(p["id"]) for p in shown) == [1, 9, 11, 12]
    sync.KEEP_COPY_IF_NO_ORIGINAL = True
    print("rules OK")


def test_end_to_end():
    """Full main() with the monday API and downloads replaced by local data."""
    def col(cid, text, files=None):
        c = {"id": cid, "text": text}
        if cid == "mirror57":
            c = {"id": cid, "text": None, "display_value": text}
        if files is not None:
            c["files"] = [{"name": n, "asset": {"id": a, "file_extension": os.path.splitext(n)[1]}} for a, n in files]
        return c

    def raw(id_, name, status, shelf, products, extra, order, order_old, sub, sub_old, files, res=None):
        res = res or {}
        return {"id": str(id_), "name": name, "created_at": "2026-01-01T00:00:%02dZ" % id_, "column_values": [
            col("status", status), col("status5", shelf), col("dropdown3", products), col("dropdown", extra),
            col("date_mkxwkebk", order), col("date_1", order_old), col("date_mkxwp899", sub), col("date2", sub_old),
            col("files", "", files)] + [col(c, v) for c, v in res.items()]}

    blobs = {
        "a1": shp_zip("k_ono_3d", [K_ONO]),
        "a2": shp_zip("gv_haifa", [HAIFA], shape_type=shapefile.POLYGONZ),
        "a3": URBINO_KML,
        "a4": shp_zip("USFIA", [USFIA]),
        "a5": b"AC1027 dwg",
        "a6": shp_zip("TZENZURA", [TZENZURA]),
        "a7": shp_zip("taza_border", [RISHON_BOX], folder="RISHON/"),
        "a8": shp_zip("strips", [K_ONO], shape_type=shapefile.POLYLINE, lines=True),
        "a9": shp_zip("gezer", [RISHON_BOX]),
    }
    board = [
        raw(1, "קריית אונו - צילומים 2026", "Ready to Delivery", "New Flight", "3D, Orthophoto, Oblique", "True Ortho", "2026-09-03", "2026-09-03", "2026-11-25", "2026-11-25", [("a1", "K_ONO_3D.zip")],
            res={"status52": "3", "status41": "5", "status28": "", "dup__of_______________1": "5",
                 "mirror57": "2026-06-24, 2026-04-24, 2026-06-13, 2026-04-24"}),
        raw(2, "קריית אונו - צילומים 2026 (copy)", "Ready to Delivery", "New Flight", "3D", "", "2026-09-03", "", "", "", [("a1", "K_ONO_3D.zip")]),
        raw(3, "חיפה 2025", "Ready to Delivery", "New Flight", "3D", "", "", "2025-11-23", "", "2026-03-30", [("a2", "gv_haifa_2023_plt.zip")]),
        raw(4, "איטליה 2025 - Urbino East", "Delivered", "New Flight", "3D", "", "2025-11-06", "", "2025-12-04", "", [("a3", "Urbino.kml")],
            res={"status52": "2.5", "status41": "7.5", "status28": "10"}),
        raw(5, "עספיא 2025", "Data Processing", "New Flight", "3D", "", "2025-11-03", "", "", "", [("a5", "שטח שיפוט.dwg"), ("a4", "USFIA.zip")]),
        raw(6, "הוד השרון - 2024", "Interpretation", "New Flight", "Orthophoto", "", "2024-03-26", "", "", "", [("a6", "HOD_HASHARON_TZENZURA.zip")]),
        raw(7, "עיריית ראשון לציון - 2025", "Flight Pipeline", "New Flight", "3D", "", "2025-11-02", "", "", "", [("a7", "RISHON.zip")]),
        raw(8, "אורתופוטו מהמדף לב השרון 2026", "Ready to Delivery", "Of The Shelf", "Orthophoto", "", "2026-11-08", "", "", "", [("a7", "x.zip")]),
        raw(9, "רצועות טיסה בלבד", "Data Processing", "New Flight", "3D", "", "2026-01-01", "", "", "", [("a8", "strips.zip")]),
        raw(10, "מועצה אזורית גזר 2025 (copy)", "Data Processing", "New Flight", "Orthophoto, DTM", "", "2025-11-16", "", "", "", [("a9", "GEZER.zip")]),
        raw(11, "בלי תיחום", "Data Processing", "New Flight", "3D", "", "2026-01-01", "", "", "", []),
    ]
    downloads = []

    archive = [
        raw(21, "הוד השרון 2023", "Ready to Delivery", "New Flight", "Oblique, 3Dsim", "", "", "2023-03-28", "", "2023-07-11", [("a9", "AOI_HOD.zip")]),
        raw(22, "הוד השרון 2023", "Ready to Delivery", "New Flight", "Oblique, 3Dsim", "", "", "2023-03-28", "", "2023-07-11", [("a9", "AOI_HOD.zip")]),
    ]

    def fake_gql(query, variables=None, retries=4):
        if "items_page" in query:
            rows = board if variables["board"] == ["4762701524"] else archive
            return {"boards": [{"items_page": {"cursor": None, "items": rows}}]}
        return {"assets": [{"id": a, "name": a, "file_size": len(blobs[a]), "public_url": "mem://" + a} for a in variables["ids"]]}

    class FakeResponse:
        def __init__(self, content):
            self.content = content

        def raise_for_status(self):
            pass

    def fake_get(url, timeout=None):
        downloads.append(url)
        return FakeResponse(blobs[url.split("//")[1]])

    tmp = tempfile.mkdtemp()
    sync.gql, sync.requests.get = fake_gql, fake_get
    sync.DRY_RUN = False
    sync.OUTPUT_GEOJSON = os.path.join(tmp, "site", "data", "projects.geojson")
    sync.CACHE_FILE = os.path.join(tmp, "cache", "aoi_cache.json")
    sync.REPORT_FILE = os.path.join(tmp, "reports", "sync_report.csv")
    sync.main()

    out = json.load(open(sync.OUTPUT_GEOJSON, encoding="utf-8"))
    by_name = {f["properties"]["name"]: f for f in out["features"]}
    assert sorted(by_name) == sorted(["קריית אונו - צילומים 2026", "חיפה 2025", "איטליה 2025 - Urbino East", "עספיא 2025",
                                      "מועצה אזורית גזר 2025", "הוד השרון 2023"]), sorted(by_name)
    hod = by_name["הוד השרון 2023"]["properties"]
    assert hod["products"] == ["Oblique", "3D"] and hod["order"] == "2023-03-28", hod
    assert hod["url"].endswith("/boards/9936151051/pulses/21") and hod["board"] == "Projects Main Board - Archive", hod
    ono = by_name["קריית אונו - צילומים 2026"]["properties"]
    assert ono["products"] == ["3D", "Orthophoto", "Oblique"] and ono["extra"] == ["True Ortho"]
    assert ono["order"] == "2026-09-03" and ono["submitted"] == "2026-11-25" and ono["status"] == "Ready to Delivery"
    assert ono["url"].endswith("/boards/4762701524/pulses/1") and 7 < ono["area_km2"] < 10, ono
    # resolution only for ordered products, and only when filled (ortho is ordered but its resolution is empty)
    assert ono["resolution"] == [{"product": "3D", "cm": "3"}, {"product": "Oblique", "cm": "5"}, {"product": "True Ortho", "cm": "5"}], ono["resolution"]
    # Urbino ordered only 3D: the oblique and ortho values on its row are not shown
    assert by_name["איטליה 2025 - Urbino East"]["properties"]["resolution"] == [{"product": "3D", "cm": "2.5"}]
    # flight dates: unique and in date order; no linked flight gives an empty list
    assert ono["flights"] == ["2026-04-24", "2026-06-13", "2026-06-24"], ono["flights"]
    assert by_name["חיפה 2025"]["properties"]["flights"] == []
    assert "status_colors" not in out["meta"]
    haifa = by_name["חיפה 2025"]["properties"]
    assert haifa["order"] == "2025-11-23" and haifa["submitted"] == "2026-03-30", "date fallbacks"
    assert by_name["איטליה 2025 - Urbino East"]["geometry"]["type"] == "MultiPolygon"
    assert len(by_name["חיפה 2025"]["geometry"]["coordinates"][0][0]) == 2, "Z dropped"
    report = open(sync.REPORT_FILE, encoding="utf-8-sig").read()
    assert "no boundary polygon in AOI" in report and "unsupported file type" in report and "dropped: copy" in report

    first = len(downloads)
    sync.main()  # second run: everything comes from the cache
    assert len(downloads) == first, "second run must not download again"
    print("end to end OK (%d projects, %d downloads)" % (len(out["features"]), first))
    return sync.OUTPUT_GEOJSON


if __name__ == "__main__":
    test_parsers()
    test_rules()
    path = test_end_to_end()
    if len(sys.argv) > 1:  # optional: copy the test output somewhere, e.g. site/data/projects.geojson
        os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
        with open(path, encoding="utf-8") as src, open(sys.argv[1], "w", encoding="utf-8") as dst:
            dst.write(src.read())
