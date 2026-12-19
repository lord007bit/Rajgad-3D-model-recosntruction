"""Local metric frame, crest skeleton and interpretive plan synthesis for Torna.

Torna (Prachandagad) is recorded here from the published architectural record
rather than machine-readable geodata: no OpenStreetMap footprint or open
elevation product for the site is reachable from this environment, so the
perimeter below is an interpretive synthesis of the published plan record
(the Marathi fort plan and the trekking/historical literature) and the terrain
is built on a synthetic regional DEM in build_torna.py whose summit is
normalised to the surveyed 1403 m.

Provisional layout (published accounts differ on machi orientation):
the massif runs east-west — Zunjar Machi projects east from the summit with
Bhel and Hanuman bastions on the way, Budhla Machi lies west/southwest with
the Kapoor Tank, and the Bini–Kothi Darwaza entrance climbs the north-west
shoulder from Velhe. Coordinates: 18.2761 N, 73.6227 E (Wikipedia infobox).

Frame: origin at the summit, +X east, +Z south, north = -Z. The datum sits at
700 m, a model elevation offset; the summit is normalised to exactly
1403 m in build_torna.py.
"""
from pathlib import Path
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon

LAT, LON = 18.2761, 73.6227        # WGS84 of the Torna summit plateau (Wikipedia)
DATUM = 700.0                      # metres above sea level at the local origin
LAT_M, LON_M = 111_060., 105_145.  # local scale of one latitude/longitude degree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'public' / 'assets'

# Crest skeletons: (points, crest height at the first point, crest height at the
# last, cross-slope fall per metre off the crest). These four spines drive the
# synthetic DEM: the plateau, the two great machis and the ascent shoulder.
CRESTS = {
    'Summit': ([(0, -150), (0, 30)], 1403.0, 1399.0, 0.10),
    'Zunjar': ([(50, -10), (230, 0), (430, 15), (620, 40), (780, 65)], 1398.0, 1150.0, 0.90),
    'Budhla': ([(-30, 50), (-230, 110), (-430, 165), (-620, 215)], 1400.0, 1180.0, 0.80),
    'Approach': ([(-30, -60), (-90, -170), (-150, -290), (-200, -400)], 1398.0, 1150.0, 0.95),
}

# Interpretive summit-perimeter plan (synthesis of the published record; no
# machine-readable geodata was available in this environment): the closed wall line runs the
# eastern Zunjar ridge, the western Budhla lobe, and climbs the north-west
# approach shoulder past the Bini gate, closing across the summit saddle.
OUTLINE = [(140, -150), (240, -80), (360, -40), (500, -15), (640, 5), (770, 25),
           (830, 65), (750, 120), (600, 100), (430, 80), (270, 60),
           (150, 105), (30, 150), (-100, 175), (-240, 195), (-430, 245),
           (-600, 295), (-690, 300), (-740, 255), (-660, 200), (-520, 155),
           (-370, 110), (-230, 65), (-130, 25), (-180, -80), (-235, -230),
           (-280, -380), (-250, -470), (-160, -480), (-115, -380), (-80, -270),
           (-45, -180), (30, -215)]

# Ascent route from the Velhe shoulder below the north-west face to the summit
# plateau; the outer portion is the fortified Bini–Kothi entrance passage.
ASCENT = [(-350, -560), (-275, -455), (-215, -330), (-150, -265), (-95, -205),
          (-45, -140), (0, -70)]

# Gateway anchors (placed, not snapped, unless noted): Bini sits on the interpreted
# perimeter; Kothi stands on the ascent inside the curtain; Kokan and Vinola are
# the documented secondary gates on the southern wall.
BINI = (-300, -430)    # anchor outside the outline for projection onto the wall
KOTHI = (-95, -205)
KOKAN = (-120, 240)    # anchor south of the western saddle, toward Budhla
VINOLA = (75, 210)     # anchor south of the summit plateau

# Documented anchors: Menghai Devi and Toranjai temples, the Kothi storehouse,
# Lakadkhaana wood store, and the named tanks of the published plan.
ANCHORS = {'Menghai Devi temple': (60, -80), 'Toranjai temple': (-20, -185),
           'Kothi storehouse': (-140, -235), 'Lakadkhaana': (-170, -150),
           'Kapoor Tank': (-450, 175), 'Banal tank': (35, 10),
           'Mahalgav tank': (85, -30), 'Khamb tank': (-15, -95),
           'Kothi cistern': (-125, -255), 'Zunjar cistern': (540, 70)}

outline = Polygon(OUTLINE)
if not outline.is_valid:
    outline = outline.buffer(0)

# ---------------------------------------------------------------- region map
_spines = {name: LineString(pts) for name, (pts, *_ ) in CRESTS.items()}


def region(x, z):
    """Label the nearest crest system — the section a point belongs to."""
    p = Point(x, z)
    best, label = _spines['Summit'].distance(p), 'Summit'
    for name, line in _spines.items():
        if name == 'Summit': continue
        d = line.distance(p)
        if d < best: best, label = d, name
    return label


def context_elevation(x, z):
    """Synthetic 25.6 km regional horizon: Konkan lowlands fall away to the west,
    the Deccan plateau rim rises to the east, with gentle regional undulation.
    Accepts scalars or numpy grids (vectorised, like the Rajgad horizon)."""
    t = (x + 12_750.) / 25_500.
    base = 555. + 250. * t
    base += 18. * np.sin(x * 0.0007 + z * 0.0004) + 12. * np.cos(z * 0.0009)
    return base


def snapped_gate(anchor):
    """Project a gateway anchor onto the interpreted perimeter (Bini pattern)
    and return its position with the local wall tangent as gateway angle."""
    p = outline.exterior.interpolate(outline.exterior.project(Point(*anchor)))
    a = outline.exterior.interpolate(max(0., outline.exterior.project(p) - 1.))
    b = outline.exterior.interpolate(min(outline.exterior.length, outline.exterior.project(p) + 1.))
    ang = math.atan2(b.y - a.y, b.x - a.x)
    return p.x, p.y, ang
