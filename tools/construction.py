"""Shared 17th-century Deccan fort construction emitters used by every fort pipeline.

Pipelines keep their own geography, terrain and orchestration; this module provides
the common architectural vocabulary: coursed-basalt walls, drum bastions, arched
gateways, pitched-roof Deccan houses, rock-cut cisterns, ceremonial pennants and
vegetation canopies. Geometry is emitted in metres with the pipeline's terrain
samplers injected through ``Fortworks.set_terrain``.
"""
import math, random
from collections import defaultdict
import numpy as np
from mesh import Geometry
from shapely.geometry import Polygon
from shapely.ops import triangulate


def housegeom(w, d, ht=3.1, temple=False, veranda=True):
    """Emit one modular Deccan house: basalt plinth, lime walls, timber joinery and a pitched clay-tile roof."""
    g = Geometry(); g.box('basalt', 0, 0, 0, w + .9, .7, d + .9, scale=2.7)
    g.box('lime', 0, .68, 0, w, ht, d, scale=4)
    for side in [-1, 1]: g.box('teak', 0, .7 + ht - .23, side * d / 2, w + .2, .26, .22)
    g.box('teak', 0, .72, -d / 2 - .06, min(1.42, w * .2), 2.24, .14)
    for j in [-1, 1]: g.box('teak', j * .82, .7, -d / 2 - .07, .17, 2.45, .20)
    g.box('teak', 0, 3.02, -d / 2 - .1, 1.85, .22, .19)
    for off in [.95, 1.85, 2.54]: g.box('Iron_fittings', 0, off, -d / 2 - .14, 1.35, .065, .065)
    bays = max(2, round(w / 4));
    for j in range(bays):
        u = -w / 2 + (j + .5) * w / bays
        if abs(u) > 1.4:
            g.box('teak', u, 1.8, -d / 2 - .07, 1.05, 1.12, .16)
            g.box('basalt', u, 1.72, -d / 2 - .1, 1.28, .12, .28)
        g.box('teak', u, 1.65, d / 2 + .04, .91, 1.1, .12)
        g.box('teak', u, .7, d / 2 + .07, .15, ht, .17)
    for side in [-1, 1]:
        for at in [-.27, .27]: g.box('teak', side * (w / 2 + .045), 1.7, d * at, .14, 1.05, .88)
        for at in [-.49, .49]: g.box('teak', side * (w / 2 + .015), .69, d * at, .19, ht, .21)
    eave = ht + .7; W = w / 2 + .7; D = d / 2 + .65; ridge = max(.15, W - D * .68); rise = max(1.15, min(3.9, d * .34)); L = (-ridge, eave + rise, 0); R = (ridge, eave + rise, 0)
    corners = [(-W, eave, -D), (W, eave, -D), (W, eave, D), (-W, eave, D)]
    for f in [[corners[0], L, R, corners[1]], [corners[1], R, corners[2]], [corners[2], R, L, corners[3]], [corners[3], L, corners[0]]]: g.face('clay_tile', f, 2.2, up=True)
    g.box('clay_tile', 0, eave + rise - .06, 0, ridge * 2 + .25, .2, .26)
    for side in [-1, 1]: g.box('teak', 0, eave - .16, side * D, W * 2, .2, .16)
    if veranda:
        depth = 1.6; g.box('basalt', 0, 0, -d / 2 - depth / 2, w + .5, .54, depth + .3)
        for j in range(bays + 1):
            xx = -w / 2 + j * w / bays; g.box('teak', xx, .54, -d / 2 - depth, .22, eave - .86, .22); g.box('basalt', xx, .5, -d / 2 - depth, .4, .3, .4)
        g.box('teak', 0, eave - .48, -d / 2 - depth, w + .6, .24, .23)
        g.face('clay_tile', [(-W, eave + .15, -d / 2), (W, eave + .15, -d / 2), (W, eave - .36, -D - depth), (-W, eave - .36, -D - depth)], 2.2, up=True)
    if temple:
        radius = min(w, d) * .23
        for i in range(4): g.frustum('basalt', w * .26, eave + rise * .4 + i * .65, 0, radius * (1 - i * .19), radius * (.78 - i * .17), .85, 8, math.pi / 8)
        g.frustum('lime', w * .26, eave + rise * .4 + 2.7, 0, radius * .3, .03, 1.25, 8)
    return g


def footrect(poly):
    """Return centroid, width, depth and rotation of a footprint polygon's minimum rotated rectangle."""
    r = list(poly.minimum_rotated_rectangle.exterior.coords); a, b, c = r[0:3]; w, d = math.dist(a, b), math.dist(b, c); ang = math.atan2(b[1] - a[1], b[0] - a[0]);
    if d > w: w, d = d, w; ang += math.pi / 2
    return poly.centroid.x, poly.centroid.y, w, d, ang


def canopy(g, cx, y, cz, r, h, mat):
    """Emit one faceted dry-deciduous tree canopy into geometry ``g``."""
    sides = 7; angle = random.random() * 6; lo = []; hi = []
    for j in range(sides):
        a = j * math.tau / sides + angle; rr = r * random.uniform(.8, 1.15); lo.append((cx + rr * math.cos(a), y + h * .25 + random.uniform(-.2, .2), cz + rr * math.sin(a))); hi.append((cx + rr * .75 * math.cos(a), y + h * .67, cz + rr * .75 * math.sin(a)))
    for j in range(sides):
        k = (j + 1) % sides; g.face(mat, [lo[j], hi[j], hi[k], lo[k]]); g.face(mat, [hi[k], hi[j], (cx, y + h, cz)], up=True); g.face(mat, [lo[j], lo[k], (cx, y, cz)])


class Fortworks:
    """Inventory registration plus reusable architectural emitters for one fort build."""

    def __init__(self, model, groups, land, prefix='RG'):
        self.model = model
        self.groups = groups
        self.land = land
        self.prefix = prefix
        self.inventory = []
        self.occupied = []
        self.modules = {}
        self._height = None
        self._heights = None

    def set_terrain(self, height, heights):
        """Inject the pipeline's terrain samplers once the DEM exists."""
        self._height = height
        self._heights = heights

    def register(self, name, sec, kind, grade, source, desc, g=None, mesh=None, **kwargs):
        """Attach one inventory record to a named node under its section group."""
        code = f'{self.prefix}-{len(self.inventory) + 1:03d}'
        if g is not None: mesh = self.model.mesh(name, g)
        node = self.model.node(f'{code}_{name.replace(" ", "_")}', self.groups.get(sec, self.land), mesh=mesh, extras={'inventoryId': code, 'evidence': grade, 'reference': source}, **kwargs)
        self.inventory.append({'id': code, 'name': name, 'section': sec, 'category': kind, 'evidence': grade, 'source': source, 'description': desc, 'node': node})
        return node

    def wallcourse(self, points, label, region, gates, source, desc, width=3.5, height=5.5, section=None, accept=None):
        """Subdivide a boundary polyline into coursed wall segments and register one record per section.

        ``section`` forces one section (e.g. a citadel enclosure); ``accept`` can veto
        segments by midpoint. Gate positions leave a gap for the gateway structure.
        """
        parts = defaultdict(Geometry)
        for a, b in zip(points, points[1:]):
            length = math.dist(a, b); count = max(1, math.ceil(length / 7.0))
            ps = np.linspace(a, b, count + 1)
            for aa, bb in zip(ps, ps[1:]):
                x, z = (aa + bb) / 2; sec = section if section else region(x, z)
                if accept is not None and not accept(x, z, sec): continue
                if any(math.hypot(x - gx, z - gz) < 4.6 for _, gx, gz, * _ in gates): continue
                self.wall(parts[sec], aa, bb, width, height)
        for sec, g in parts.items():
            self.register(label, sec, 'Fortification', 'Plan-derived', source, desc, g)

    def wall(self, g, a, b, w=2.65, h=4.8, parapet=True):
        """Emit one coursed-basalt wall segment with foundation, wall walk, parapet and merlons."""
        height = self._height
        dx, dz = b[0] - a[0], b[1] - a[1]; length = math.hypot(dx, dz)
        if length < .1: return
        nx, nz = -dz / length, dx / length; ha, hb = height(*a), height(*b)
        def v(p, k, y, el): return (p[0] + k * nx, el + y, p[1] + k * nz)
        depth = max(3.3, ha - min(height(a[0] + nx * w / 2, a[1] + nz * w / 2), height(a[0] - nx * w / 2, a[1] - nz * w / 2)) + 1.6, hb - min(height(b[0] + nx * w / 2, b[1] + nz * w / 2), height(b[0] - nx * w / 2, b[1] - nz * w / 2)) + 1.6)
        for low, top, lo, hi in [(-depth, h, -w / 2, w / 2), *([(h, h + 1.05, -w / 2, -w / 2 + .53), (h, h + .65, w / 2 - .46, w / 2)] if parapet else [])]:
            A = v(a, lo, low, ha); B = v(b, lo, low, hb); C = v(b, hi, low, hb); D = v(a, hi, low, ha)
            E = v(a, lo, top, ha); F = v(b, lo, top, hb); G = v(b, hi, top, hb); I = v(a, hi, top, ha)
            for face in [[A, E, F, B], [B, F, G, C], [C, G, I, D], [D, I, E, A]]: g.face('basalt', face, 3)
            g.face('basalt', [E, I, G, F], 3, up=True)
        if parapet:
            ang = math.atan2(dz, dx); count = max(1, int(length / 3.9))
            for i in range(count):
                t = (i + .5) / count; cx = a[0] + dx * t - nx * (w / 2 - .27); cz = a[1] + dz * t - nz * (w / 2 - .27)
                g.box('basalt', cx, ha + (hb - ha) * t + h + .95, cz, 1.35, .69, .52, ang, 3.)

    def bastion(self, name, x, z, sec, r, src, grade='Plan-derived'):
        """Emit a battered circular drum bastion with recessed wall walk and crenellated parapet."""
        height = self._height
        g = Geometry(); h = height(x, z); g.frustum('basalt', x, h - 4, z, r * 1.12, r, 10.7, 24, scale=3.)
        g.frustum('basalt', x, h + 6.4, z, r + .23, r + .23, .45, 24, scale=3.)
        for i in range(28):
            a, b = i * math.tau / 28, (i + 1) * math.tau / 28; ca, sa = math.cos(a), math.sin(a); cb, sb = math.cos(b), math.sin(b); top = h + 7.62
            ps = [(x + r * ca, h + 6.85, z + r * sa), (x + r * ca, top, z + r * sa), (x + r * cb, top, z + r * sb), (x + r * cb, h + 6.85, z + r * sb)]
            g.face('basalt', ps, 3); ri = r - .6
            g.face('basalt', [(x + ri * ca, top, z + ri * sa), (x + ri * ca, h + 6.85, z + ri * sa), (x + ri * cb, h + 6.85, z + ri * sb), (x + ri * cb, top, z + ri * sb)], 3)
            g.face('basalt', [ps[1], (x + ri * ca, top, z + ri * sa), (x + ri * cb, top, z + ri * sb), ps[2]], 3, up=True)
            if i % 2 == 0: g.box('basalt', x + (r - .3) * ca, top, z + (r - .3) * sa, 1.2, .72, .64, a + math.pi / 2, 3)
        self.register(name, sec, 'Bastion', grade, src, 'Battered circular masonry drum with a recessed wall walk and crenellated parapet. Upper masonry is reconstructed.', g)

    def gateway(self, label, x, z, ang, sec, source, grade='Plan-derived', desc='Mapped gateway, aligned to the reconstructed perimeter. Timber leaves, barrel arch and stair approach are architectural hypotheses.'):
        """Emit a fortified arched gateway with flanking towers, timber leaves, merlons and stair approach."""
        height = self._height
        h = height(x, z) + .1; g = Geometry(); ca, sa = math.cos(ang), math.sin(ang)
        def P(u, v, w): return (x + u * ca - w * sa, h + v, z + u * sa + w * ca)
        for s in [-1, 1]:
            cx, cy, cz = P(s * 3.55, -2, 0); g.box('basalt', cx, cy, cz, 3.65, 9, 4.4, ang, 2.5)
            cx, cy, cz = P(s * 1.84, 0, -.4); g.box('teak', cx, cy, cz, .28, 3.5, 2.9, ang)
        for i in range(18):
            a, b = i * math.pi / 18, (i + 1) * math.pi / 18
            u, v = 1.75 * math.cos(a), 3.35 + 1.75 * math.sin(a); U, V = 1.75 * math.cos(b), 3.35 + 1.75 * math.sin(b)
            for dep in [-2.2, 2.2]: g.face('basalt', [P(u, v, dep), P(u, 7, dep), P(U, 7, dep), P(U, V, dep)] if dep < 0 else [P(U, V, dep), P(U, 7, dep), P(u, 7, dep), P(u, v, dep)], 2.2)
            g.face('basalt', [P(u, v, -2.2), P(U, V, -2.2), P(U, V, 2.2), P(u, v, 2.2)], 2.2)
        g.box('basalt', x, h + 6.85, z, 10.95, .45, 4.95, ang)
        for i in range(6):
            px, py, pz = P(-4.9 + i * 1.96, 7.3, -1.85); g.box('basalt', px, py, pz, 1.14, .85, .65, ang)
        for i in range(10):
            px, py, pz = P(0, -.14 * i, -2.6 - i * .42); g.box('basalt', px, py - .45, pz, 3.9, .45, .46, ang)
        self.register(label, sec, 'Gateway', grade, source, desc, g)

    def building(self, name, sec, x, z, w, d, ang, grade, source, kind='Residence', temple=False, ht=3.1):
        """Place one modular building on the terrain with a stepped basalt foundation and register it."""
        heights = self._heights
        ca, sa = math.cos(ang), math.sin(ang); corners = [(x + u * ca - v * sa, z + u * sa + v * ca) for u, v in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]
        hh = heights(corners); y = float(hh.max()) + .04; key = (round(w, 2), round(d, 2), ht, temple)
        if key not in self.modules: self.modules[key] = self.model.mesh(f'{kind}_module_{len(self.modules) + 1:03d}', housegeom(w, d, ht, temple))
        node = self.register(name, sec, kind, grade, source, 'Basalt plinth, lime-finished walling, timber joinery and a pitched clay-tile roof. Lost upper work is inferred; interior finishes are not reconstructed.', mesh=self.modules[key], translation=[x, y, z], rotation=[0, -math.sin(ang / 2), 0, math.cos(ang / 2)])
        foundation = Geometry(); deep = max(.35, y - float(hh.min()) + .25); foundation.box('basalt', 0, -deep, 0, w + .85, deep, d + .85, scale=3.)
        self.model.node('Stepped_foundation', node, mesh=self.model.mesh('Plinth', foundation)); self.occupied.append(Polygon(corners).buffer(4))

    def cistern(self, points, level):
        """Emit a rock-cut cistern: triangulated water surface plus basalt lining along the rim."""
        height = self._height
        poly = Polygon(points).buffer(0); g = Geometry()
        for tri in triangulate(poly):
            if poly.covers(tri.representative_point()): g.face('Reservoir_water', [(xx, level, zz) for xx, zz in list(tri.exterior.coords)[:3]], up=True)
        for a, b in zip(points, points[1:]):
            ln = math.dist(a, b)
            if ln < .08: continue
            xx, zz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; ang = math.atan2(b[1] - a[1], b[0] - a[0]); y = min(height(xx, zz) - 1.1, level - 1.2)
            g.box('basalt', xx, y, zz, ln + .05, level - y + .36, 1.15, ang, 2.5)
        return g

    def pennant(self, x, z, h, sec, parent):
        """Emit a ceremonial saffron pennant on a tapered mast and register it under ``parent``."""
        height = self._height
        g = Geometry(); y = height(x, z); g.frustum('basalt', x, y - .2, z, 1.2, .88, .9, 8); g.frustum('teak', x, y + .6, z, .14, .085, h, 8)
        for a in range(5):
            u = a / 5; v = (a + 1) / 5; pts = [(x + u * 3.8, y + h - .15 - u * .35, z + math.sin(u * 8) * .25), (x + v * 3.8, y + h - .15 - v * .35, z + math.sin(v * 8) * .25), (x + v * 3.8, y + h - 1.9 + v * 1.4, z + math.sin(v * 8) * .25), (x + u * 3.8, y + h - 1.9 + u * 1.4, z + math.sin(u * 8) * .25)]
            g.face('Saffron_cloth', pts); g.face('Saffron_cloth', list(reversed(pts)))
        self.model.node('Ceremonial_pennant', parent, mesh=self.model.mesh('Saffron_pennant', g))
