#!/usr/bin/env python3
"""Build the historical 3D reconstruction of Torna (Prachandagad), c. 1674 CE.

Shared emitters live in construction.py (proven byte-identical on Rajgad);
this pipeline owns Torna's terrain synthesis, digitised plan and inventory.
All model geometry is local to the 700 m datum (metres above sea level = local + 700).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import math, random, json, csv, zipfile
from collections import defaultdict
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from scipy.ndimage import gaussian_filter, distance_transform_edt, uniform_filter
from scipy.interpolate import RegularGridInterpolator
from scipy.signal import savgol_filter

from materials import register_materials
import ground
from mesh import Geometry, Model
from construction import Fortworks, canopy
import torna_geography as tg
from torna_geography import DATUM, OUT, ROOT, outline, region, ANCHORS, ASCENT, BINI, KOTHI, KOKAN, VINOLA

seed = 1670
random.seed(seed)
rng = np.random.default_rng(seed)

# ---------------------------------------------------------------- terrain
print('Constructing the Torna ridge system...', flush=True)
xs = np.arange(-1472, 1473, 8, dtype=float)
zs = np.arange(-1152, 1153, 8, dtype=float)
XX, ZZ = np.meshgrid(xs, zs)
shape = XX.shape
pts = shapely.points(XX.ravel(), ZZ.ravel())

# Base elevation: distance-weighted blend of the four crest systems. Each spine
# contributes its crest height at the projection point minus cross-slope fall.
w_sum = np.zeros(shape)
base = np.zeros(shape)
d_min = np.full(shape, np.inf)
for name, (cp, h0, h1, fall) in tg.CRESTS.items():
    line = LineString(cp)
    d = shapely.distance(line, pts).reshape(shape)
    s = shapely.line_locate_point(line, pts).reshape(shape)
    crest = h0 + (h1 - h0) * np.clip(s / line.length, 0., 1.)
    w = 1. / (d * d + 25.)
    w_sum += w
    base += w * (crest - d * fall)
    d_min = np.minimum(d_min, d)
base /= w_sum
# Beyond the ridge system the shoulders settle onto the regional horizon instead
# of letting the inverse-distance crests fall unrealistically far below it.
far = np.clip((d_min - 600.) / 600., 0., 1.)
base = base * (1. - far) + tg.context_elevation(XX, ZZ) * far
base = gaussian_filter(base, 5)

# Regional detail: broad landform, hillslope texture, rock on the steeps.
detail = gaussian_filter(rng.normal(0, 1, shape), 6) * 12.
mid = gaussian_filter(rng.normal(0, 1, shape), 1.5) * 2.4
small = gaussian_filter(rng.normal(0, 1, shape), .6) * .9
height = base + detail + mid + small
grad_x, grad_z = np.gradient(height, 8, 8)
slope = np.hypot(grad_x, grad_z)
height += (slope > .9) * (small * 2.6 + mid * 1.2)

# Outside the digitised wall line the shoulders fall away: steepen the exterior
# so the fort reads as a mountain stronghold rather than a floating platform.
mask = shapely.contains_xy(outline, XX, ZZ)
grad_x, grad_z = np.gradient(height, 8, 8)
slope = np.hypot(grad_x, grad_z)
edge = (~mask) & (slope > .70)
edge_dist = np.minimum(distance_transform_edt(mask), 60.)
cliff = np.where(edge, (slope - .70) * edge_dist, 0.)
height = height - cliff * .65
height = uniform_filter(height, size=25)
height = savgol_filter(height, 11, 3)

# Summit normalisation: the surveyed crown reaches exactly 1403 m ASL.
summit_r = np.hypot(XX - 0., ZZ + 60.)
zone = mask & (summit_r < 130.)
peak_i = np.unravel_index(np.argmax(np.where(zone, height, -np.inf)), height.shape)
peak_r = float(summit_r[peak_i])
delta = (1403. - float(height[peak_i])) / math.exp(-(peak_r / 130.) ** 2)
height = np.minimum(height + delta * np.exp(-(summit_r / 130.) ** 2), 1403.)
print(f'  summit normalisation: {delta:+.2f} m', flush=True)
height = height - DATUM

# ------------------------------------------------------- model scaffolding
sections = ['Summit Plateau', 'Zunjar Machi', 'Budhla Machi', 'Entrance Approach']
model = Model(scene='Torna — Prachandagad | c. 1674 CE', root='Torna_Fort_1674',
              origin=(tg.LON, tg.LAT, DATUM),
              generator='Fort Atlas | Torna reconstruction pipeline 1.0',
              copyright='Plan: interpretive synthesis of the published record of Torna. '
                        'Terrain: synthetic regional DEM normalised to the surveyed 1403 m summit.')
groups = {s: model.node(f'{i + 1:02d}_{s.replace(" ", "_")}', 0) for i, s in enumerate(sections)}
land = model.node('00_Torna_Terrain', 0)
fw = Fortworks(model, groups, land, prefix='TN')
register, building, inventory, occupied = fw.register, fw.building, fw.inventory, fw.occupied

# Terrain query callables (same pattern as the Rajgad pipeline).
interp = RegularGridInterpolator((zs, xs), height, bounds_error=False, fill_value=None)
def h_local(x, z): return float(interp([[z, x]])[0])
def h_many(points):
    p = np.asarray(points); return interp(np.stack([p[:, 1], p[:, 0]], axis=1))

print('Laying the perimeter, gateways and bastions...', flush=True)
TEXTURES = OUT / 'textures' / 'torna'
register_materials(model, TEXTURES)
fw.set_terrain(h_local, h_many)
ground.emit_terrain(model, land, xs, zs, XX, ZZ, height, interp, h_local, TEXTURES,
                    ROOT / 'research' / 'source', (2944, 2304), tg.context_elevation, rng,
                    'Synthetic regional DEM built from the interpreted Torna crest skeleton; '
                    '8 m grid is interpolation, not survey accuracy.',
                    'Synthetic regional horizon, 128 m context grid; no open elevation product '
                    'was available for the site.')

WALL_DESC = ('Continuous coursed-basalt curtain walls, wall walks and merlons along the interpretive '
             'hill plan; wall section and merlon rhythm follow Deccan precedent.')
PLAN_SRC = 'Interpretive hill plan of Torna; Deccan fort typology'
# Perimeter gates (all documented in the published record): Bini on the
# north-west approach, Kokan toward Budhla, Vinola on the southern wall.
gates = []
for gname, anchor in [('Bini Darwaza', BINI), ('Kokan Darwaza', KOKAN), ('Vinola Darwaza', VINOLA)]:
    gx, gz, gang = tg.snapped_gate(anchor)
    gates.append((gname, gx, gz, region(gx, gz), PLAN_SRC))
    fw.gateway(gname, gx, gz, gang, region(gx, gz),
               'Interpretive hill plan; gateway type-comparative', 'Plan-derived')

fw.wallcourse(list(outline.exterior.coords), 'Mountain-edge curtain wall', region, gates,
              PLAN_SRC, WALL_DESC)
inner = outline.buffer(-6., join_style='round')
inner = max(inner.geoms, key=lambda p: p.area) if inner.geom_type == 'MultiPolygon' else inner
bini_x, bini_z = gates[0][1], gates[0][2]
throat = LineString([(bini_x, bini_z), KOTHI])
fw.wallcourse(list(inner.exterior.coords), 'Inner rampart wall', region, gates, PLAN_SRC, WALL_DESC,
              width=2.5, height=4, accept=lambda x, z, sec: throat.distance(Point(x, z)) > 13.)

# Kothi Darwaza: inner transverse gate on the ascent, flanked by passage walls.
# The wall runs perpendicular to the ascent direction through the gate.
kdir = np.subtract(ASCENT[5], ASCENT[3]); kdir = kdir / np.linalg.norm(kdir)
kperp = np.array([-kdir[1], kdir[0]])
kang = math.atan2(kperp[1], kperp[0])
fw.gateway('Kothi Darwaza', KOTHI[0], KOTHI[1], kang, region(*KOTHI),
           'Interpretive hill plan; gateway type-comparative', 'Plan-derived')
throat_g = Geometry()
for side in (1, -1):
    a = np.array(KOTHI) + kperp * (side * 6.)
    b = np.array(KOTHI) + kperp * (side * 42.)
    fw.wall(throat_g, tuple(a), tuple(b), 3.5, 5.5)
register('Kothi Darwaza passage walls', 'Entrance Approach', 'Fortification', 'Plan-derived',
         'Interpretive hill plan; double-gate throat pattern',
         'Flanking coursed-basalt walls closing the passage between Bini and Kothi Darwazas.', throat_g)

# Fortified stretch of the ascent between the perimeter and the inner gate.
flank = Geometry()
a0, b0 = np.array((bini_x, bini_z)), np.array(KOTHI)
d0 = (b0 - a0) / np.linalg.norm(b0 - a0); p0 = np.array([-d0[1], d0[0]])
for side in (1, -1):
    fw.wall(flank, tuple(a0 + p0 * side * 9.), tuple(b0 + p0 * side * 9.), 2.6, 4.6)
register('Fortified entrance passage', 'Entrance Approach', 'Fortification', 'Plan-derived',
         'Interpretive hill plan; double-gate throat pattern',
         'Coursed-basalt flank walls closing the climb from Bini to Kothi Darwaza.', flank)

BASTIONS = [('Bhel bastion', (390, -75), 5.6), ('Hanuman bastion', (-65, -300), 5.2),
            ('Zunjar head bastion', (255, -105), 5.8), ('Zunjar ridge bastion I', (560, -45), 5.6),
            ('Zunjar ridge bastion II', (545, 130), 5.4), ('Zunjar terminal bastion', (865, 85), 6.8),
            ('Budhla head bastion', (-185, -35), 5.6), ('Budhla ridge bastion I', (-430, 315), 5.6),
            ('Budhla ridge bastion II', (-355, 55), 5.4), ('Budhla terminal bastion', (-775, 330), 6.8),
            ('Summit south bastion', (110, 185), 6.0), ('Approach shoulder bastion', (-315, -255), 5.8)]
for name, anchor, r in BASTIONS:
    bx, bz, _ = tg.snapped_gate(anchor)
    fw.bastion(name, bx, bz, region(bx, bz), r, 'Interpretive hill plan; bastion type-comparative')

# ------------------------------------------------------- water and buildings
print('Building the temples, stores, residences and water systems...', flush=True)


def cistern(name, anchor, radius, sec):
    """Rock-cut reservoir: polygonal rim, water plane, coping course."""
    cx, cz = anchor
    ring = [(cx + radius * (1 + .15 * math.sin(3 * a)) * math.cos(a),
             cz + radius * (1 + .15 * math.sin(3 * a)) * math.sin(a)) for a in np.linspace(0, math.tau, 11)[:-1]]
    g = fw.cistern(ring, h_local(cx, cz) - .5)
    register(name, sec, 'Water system', 'Typological',
             'Rock-cut reservoirs of Torna; Maharashtrian hill-fort water systems',
             'Rock-cut basin cut into the summit rock; rim, coping and water level are reconstructed.', g)


cistern('Kapoor Tank', ANCHORS['Kapoor Tank'], 7.5, 'Budhla Machi')
cistern('Banal tank', ANCHORS['Banal tank'], 6., 'Summit Plateau')
cistern('Mahalgav tank', ANCHORS['Mahalgav tank'], 6., 'Summit Plateau')
cistern('Khamb tank', ANCHORS['Khamb tank'], 5., 'Summit Plateau')
cistern('Kothi cistern', ANCHORS['Kothi cistern'], 5.5, 'Entrance Approach')
cistern('Zunjar cistern', ANCHORS['Zunjar cistern'], 5., 'Zunjar Machi')


def spot(anchor, w, d, tries=120, reach=45.):
    """Spiral-search around an anchor for the flattest buildable pad."""
    best, best_slope = anchor, 1e9
    for i in range(tries):
        r = reach * math.sqrt((i + 1) / tries)
        a = i * 2.39996
        cx, cz = anchor[0] + r * math.cos(a), anchor[1] + r * math.sin(a)
        if not outline.buffer(-12).contains(Point(cx, cz)): continue
        hh = [h_local(cx + u - w / 2, cz + v - d / 2) for u, v in
              [(0, 0), (w, 0), (w, d), (0, d)]]
        sl = max(hh) - min(hh)
        if sl < best_slope: best, best_slope = (cx, cz), sl
        if sl < max(.6, .12 * max(w, d)): break
    return best


SRC = {'Temple': 'Documented Menghai Devi temple; Deccan temple typology',
       'Storehouse': 'Documented Kothi granary; hill-fort storage typology',
       'Residence': 'Regional residential type; position and quantity interpretive',
       'Garrison quarter': 'Regional military accommodation type; position interpretive',
       'Watch post': 'Regional watch-post type; position interpretive',
       'Administration': 'Documented sadar court of Torna; position interpretive'}

PLAN = [
    ('Menghai Devi temple', ANCHORS['Menghai Devi temple'], 14., 11., .3, 'Temple', 'Summit Plateau'),
    ('Toranjai temple', ANCHORS['Toranjai temple'], 7., 5.5, .55, 'Temple', 'Summit Plateau'),
    ('Sadar court', (0, -30), 16., 12., .1, 'Administration', 'Summit Plateau'),
    ('Summit residence range', (75, -145), 16., 6., .1, 'Residence', 'Summit Plateau'),
    ('Summit residence range II', (-75, -125), 14., 6., 1.5, 'Residence', 'Summit Plateau'),
    ('Granary I', (100, -65), 9., 7., .15, 'Storehouse', 'Summit Plateau'),
    ('Granary II', (112, -15), 9., 7., .1, 'Storehouse', 'Summit Plateau'),
    ('Water keeper’s house', (-38, -78), 7., 5., .5, 'Residence', 'Summit Plateau'),
    ('Garrison quarter', (-105, -75), 13., 6., 1.45, 'Garrison quarter', 'Summit Plateau'),
    ('Summit watch post', (128, -165), 5., 5., 0., 'Watch post', 'Summit Plateau'),
    ('Zunjar residence I', (185, -35), 14., 6., .1, 'Residence', 'Zunjar Machi'),
    ('Zunjar residence II', (360, 5), 13., 6., .1, 'Residence', 'Zunjar Machi'),
    ('Zunjar residence III', (545, 30), 13., 6., .1, 'Residence', 'Zunjar Machi'),
    ('Garrison quarter II', (275, 48), 13., 6., .1, 'Garrison quarter', 'Zunjar Machi'),
    ('Granary III', (150, 32), 9., 7., .1, 'Storehouse', 'Zunjar Machi'),
    ('Zunjar watch post', (715, 62), 6., 6., .1, 'Watch post', 'Zunjar Machi'),
    ('Bastion guard room', (640, -8), 6., 5., .1, 'Watch post', 'Zunjar Machi'),
    ('Water keeper’s house II', (555, 88), 7., 5., .1, 'Residence', 'Zunjar Machi'),
    ('Budhla residence I', (-195, 85), 14., 6., .3, 'Residence', 'Budhla Machi'),
    ('Budhla residence II', (-415, 155), 14., 6., .3, 'Residence', 'Budhla Machi'),
    ('Granary IV', (-310, 125), 9., 7., .3, 'Storehouse', 'Budhla Machi'),
    ('Garrison quarter III', (-540, 195), 12., 6., .3, 'Garrison quarter', 'Budhla Machi'),
    ('Budhla watch post', (-670, 240), 6., 6., .3, 'Watch post', 'Budhla Machi'),
    ('Kothi storehouse', ANCHORS['Kothi storehouse'], 12., 8., .7, 'Storehouse', 'Entrance Approach'),
    ('Lakadkhaana wood store', ANCHORS['Lakadkhaana'], 8., 6., .7, 'Storehouse', 'Entrance Approach'),
    ('Gate guard house', (-195, -335), 6., 5., .8, 'Watch post', 'Entrance Approach'),
    ('Approach rest house', (-235, -430), 9., 6., .7, 'Residence', 'Entrance Approach'),
    ('Approach watch post', (-145, -125), 5., 5., .7, 'Watch post', 'Entrance Approach'),
]
for name, anchor, w, d, ang, kind, sec in PLAN:
    cx, cz = spot(anchor, w, d)
    building(name, sec, cx, cz, w, d, ang, 'Plan-derived' if kind == 'Temple' else 'Typological',
             SRC[kind], kind, temple=kind == 'Temple', ht=3.4 if kind == 'Temple' else 3.1)

# ---------------------------------------------------------------- circulation
print('Registering circulation, outcrops and pennants...', flush=True)
PATHS = [ASCENT,
         [(0, -70), (70, -80), (85, -10), (45, 55), (-30, 60), (-85, 0), (-70, -75), (0, -70)],
         [(-30, 50), (-230, 110), (-430, 165), (-620, 215)],
         [(50, -10), (230, 0), (430, 15), (620, 40), (780, 65)]]
path_lines = [LineString(p) for p in PATHS]


def grid_h(x, z):
    return height[int(round((z + 1152) / 8)), int(round((x + 1472) / 8))]


paths = defaultdict(Geometry)
for pts_poly in PATHS:
    for a, b in zip(pts_poly, pts_poly[1:]):
        length = math.dist(a, b)
        if length < .1: continue
        n = max(1, math.ceil(length / 3))
        ps = np.linspace(a, b, n + 1)
        for aa, bb in zip(ps, ps[1:]):
            xx, zz = (aa + bb) / 2
            if not outline.buffer(5).contains(Point(xx, zz)): continue
            vx, vz = bb - aa; ln = math.hypot(vx, vz)
            if ln < .3: continue
            nx, nz = -vz / ln * 1.06, vx / ln * 1.06
            g = paths[region(xx, zz)]
            ha, hb = grid_h(*aa), grid_h(*bb)
            if abs(hb - ha) / ln > .38:
                count = max(1, min(14, math.ceil(abs(ha - hb) / .22)))
                for j in range(count):
                    t = (j + .5) / count
                    g.box('basalt', aa[0] + vx * t, ha + (hb - ha) * t - .17, aa[1] + vz * t,
                          ln / count + .04, .45, 2.15, math.atan2(vz, vx), 3)
            else:
                g.face('Walkway_earth', [(aa[0] + nx, ha + .13, aa[1] + nz), (bb[0] + nx, hb + .13, bb[1] + nz),
                                         (bb[0] - nx, hb + .13, bb[1] - nz), (aa[0] - nx, ha + .13, aa[1] - nz)], up=True)
for sec, g in paths.items():
    register('Paths and stone stairs', sec, 'Circulation', 'Plan-derived',
             'Interpretive ascent route and interior tracks on the hill plan',
             'Walkable-width surface ribbons and individual treads on steep sections; alignments are interpretive.', g)

for name, anchor, sec, r in [('Budhla rock outcrop', (-645, 285), 'Budhla Machi', 14.),
                             ('Zunjar rock outcrop', (700, 115), 'Zunjar Machi', 12.),
                             ('Summit rock outcrop', (115, -135), 'Summit Plateau', 10.)]:
    g = Geometry(); ox, oz = anchor; oy = h_local(ox, oz) + r * .45
    for i in range(14):
        a, b = i * math.tau / 14, (i + 1) * math.tau / 14
        rr = r * (1 + .18 * math.sin(a * 5)); rb = r * (1 + .18 * math.sin(b * 5))
        g.face('outcrop', [(ox + rr * math.cos(a), oy - r * .5, oz + rr * math.sin(a)),
                           (ox + rr * math.cos(a), oy + r * .45, oz + rr * math.sin(a)),
                           (ox + rb * math.cos(b), oy + r * .45, oz + rb * math.sin(b)),
                           (ox + rb * math.cos(b), oy - r * .5, oz + rb * math.sin(b))], 4)
        g.face('outcrop', [(ox + rb * math.cos(b), oy + r * .45, oz + rb * math.sin(b)),
                           (ox + rr * math.cos(a), oy + r * .45, oz + rr * math.sin(a)),
                           (ox, oy + r * .95, oz)], 4, up=True)
    register(name, sec, 'Rock formation', 'Typological',
             'Sahyadri basalt landform typology; interpretive placement',
             'Natural basalt mass on the machi edge; shape is interpreted, not a photogrammetric scan.', g)

fw.pennant(-5, -110, 11, 'Summit Plateau', groups['Summit Plateau'])
fw.pennant(780, 65, 8, 'Zunjar Machi', groups['Zunjar Machi'])

# ---------------------------------------------------------------- vegetation
print('Planting native vegetation...', flush=True)
foliage = Geometry()
groves = [(random.uniform(-820, 860), random.uniform(-480, 420), random.uniform(9, 29)) for _ in range(80)]
wall_lines = [outline.exterior, inner.exterior, throat]
for i in range(1650):
    if i > 460:
        cx, cz, spread = random.choice(groves)
        x = random.gauss(cx, spread); z = random.gauss(cz, spread)
    else:
        x = random.uniform(-1500, 1500); z = random.uniform(-1050, 1050)
    p = Point(x, z)
    if any(q.contains(p) for q in occupied): continue
    if outline.contains(p) and random.random() < .78: continue
    if outline.exterior.distance(p) < 9: continue
    if any(line.distance(p) < 4.5 for line in wall_lines): continue
    if any(line.distance(p) < 4.5 for line in path_lines): continue
    hh = h_local(x, z); s = random.uniform(.7, 1.55)
    foliage.frustum('teak', x, hh - .25, z, .25 * s, .13 * s, 3.4 * s, 6)
    for k in range(3):
        canopy(foliage, x + random.uniform(-1.4, 1.4) * s, hh + 1.8 * s, z + random.uniform(-1.2, 1.2) * s,
               random.uniform(1.8, 2.6) * s, random.uniform(2.3, 3.7) * s,
               random.choice(['Leaf_olive', 'Leaf_acacia', 'Leaf_sunlit']))
model.node('Native_vegetation', land, mesh=model.mesh('Sahyadri_tree_canopies', foliage))

# ---------------------------------------------------------------- cameras
print('Embedding cameras and writing the GLB...', flush=True)
targets = []
for label, x, z, offset in [('Fort overview', -20, -40, [720, 560, -1080]),
                            ('Zunjar Machi', 450, 30, [230, 125, -70]),
                            ('Budhla Machi', -430, 165, [-235, 130, 130]),
                            ('Summit Plateau', 10, -60, [160, 118, 155]),
                            ('Entrance Approach', -170, -310, [-185, 125, -165])]:
    y = h_local(x, z)
    targets.append({'name': label, 'target': [x, y + 4, z], 'position': [x + offset[0], y + offset[1], z + offset[2]]})
    eye = np.array(targets[-1]['position']); target = np.array(targets[-1]['target'])
    back = (eye - target) / np.linalg.norm(eye - target)
    right = np.cross([0, 1, 0], back); right /= np.linalg.norm(right)
    up = np.cross(back, right)
    mat = np.eye(4); mat[:3, 0] = right; mat[:3, 1] = up; mat[:3, 2] = back; mat[:3, 3] = eye
    cam = len(model.doc.setdefault('cameras', []))
    model.doc['cameras'].append({'name': label, 'type': 'perspective',
                                 'perspective': {'yfov': .61, 'znear': .3, 'zfar': 11000}})
    model.node(f'Camera_{label.replace(" ", "_")}', 0, camera=cam, matrix=mat.T.ravel().tolist())

# ---------------------------------------------------------------- finalise
dest = OUT / 'torna_fort_historical.glb'
model.write(dest)
doc = model.doc
acs = doc['accessors']
counts = [sum(acs[p['indices']]['count'] // 3 for p in m['primitives']) for m in doc['meshes']]
rendered = sum(counts[n['mesh']] for n in doc['nodes'] if 'mesh' in n)
stats = {'filename': dest.name, 'version': '1.0', 'sizeBytes': dest.stat().st_size,
         'triangles': rendered, 'storedTriangles': sum(counts),
         'vertices': sum(acs[p['attributes']['POSITION']]['count'] for m in doc['meshes'] for p in m['primitives']),
         'meshes': len(doc['meshes']), 'nodes': len(doc['nodes']), 'materials': len(doc['materials']),
         'embeddedTextures': len(doc['textures']), 'inventoryEntries': len(inventory),
         'extentMetres': [2944, 2304], 'sampleSpacingMetres': 8,
         'sourceResolutionMetresApprox': None,
         'sourceDescription': 'Interpretive hill-plan synthesis; synthetic regional DEM normalised to the surveyed 1403 m summit',
         'altitudeDatumMetres': DATUM,
         'elevationRangeMetres': [round(float(height.min()) + DATUM, 2), round(float(height.max()) + DATUM, 2)],
         'units': 'metres', 'cameras': targets,
         'sectionCounts': {s: sum(1 for row in inventory if row['section'] == s) for s in sections}}
stats['contextExtentMetres'] = [25600, 25600]
stats['contextGridMetres'] = 128
(OUT / 'torna-model-statistics.json').write_text(json.dumps(stats, indent=2))
(OUT / 'torna-structure-inventory.json').write_text(json.dumps(inventory, indent=2))
with (OUT / 'torna-structure-inventory.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=inventory[0].keys())
    writer.writeheader(); writer.writerows(inventory)
with zipfile.ZipFile(OUT / 'torna-pbr-textures.zip', 'w', zipfile.ZIP_DEFLATED) as f:
    for path in TEXTURES.iterdir(): f.write(path, 'textures/' + path.name)
print(json.dumps({k: v for k, v in stats.items() if k != 'cameras'}, indent=2), flush=True)
