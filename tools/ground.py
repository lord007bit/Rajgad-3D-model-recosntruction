"""Terrain surfacing shared by the fort pipelines: derived ground textures,
the colour atlas, DEM mesh emission, the distant horizon ring and the
boundary skirt that joins the two surfaces without T-junction slivers."""
import shutil
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
from mesh import Geometry


def derive_ground_textures(textures, source):
    """Recolour the shared aerial and rock scans into the two ground base sets."""
    for name, src in [('Sahyadri_ground', 'aerial_grass_rock'), ('Ridge_gravel', 'rocky_terrain_02')]:
        raw = np.asarray(Image.open(source / 'materials' / f'{src}_Diffuse.jpg').convert('RGB'), dtype=float)
        luminance = raw.mean(axis=2, keepdims=True); raw = raw * .73 + luminance * .27
        Image.fromarray(np.clip(raw * np.array([1.07, 1.0, .91]), 0, 255).astype('uint8')).save(textures / f'{name}_basecolor.jpg', quality=93)
        shutil.copyfile(source / 'materials' / f'{src}_nor_gl.jpg', textures / f'{name}_normal.jpg')
        rough = np.asarray(Image.open(source / 'materials' / f'{src}_Rough.jpg').convert('L')); orm = np.stack([np.full_like(rough, 255), rough, np.zeros_like(rough)], -1); Image.fromarray(orm).save(textures / f'{name}_orm.jpg', quality=90)
    (textures / 'sahyadri_terrain_basecolor.jpg').unlink(missing_ok=True)


def emit_terrain(model, land, xs, zs, X, Z, H, interp, height, textures, source, extent, horizon, rng,
                 terrain_source, horizon_source):
    """Build the atlas-ground DEM mesh, the 128 m horizon ring and the join skirt.

    ``horizon`` maps (X, Z) to metres ASL for the regional skyline; ``extent`` is
    the documented terrain size in metres (it also sets the tiled detail scale).
    """
    derive_ground_textures(textures, source)
    ghx, ghz = np.gradient(H, 8., 8.); norm = np.stack([-ghz, np.ones_like(H), -ghx], -1); norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    base = np.arange(H.size).reshape(H.shape); a = base[:-1, :-1].ravel(); b = a + 1; c = a + len(xs); d = c + 1
    slope = np.sqrt(ghx ** 2 + ghz ** 2); noise = rng.normal(size=H.shape); macro = gaussian_filter(noise, 3.2); macro = macro / (macro.std() + .0001)
    terrain = Geometry(); tris = np.stack([a, c, b, b, c, d], 1).reshape(-1, 3)
    atlas_size = 4096; atlas = np.empty((atlas_size, atlas_size, 3), dtype='uint8')
    scans = [np.asarray(Image.open(textures / n).convert('RGB'), dtype='float32') for n in ['Sahyadri_ground_basecolor.jpg', 'Ridge_gravel_basecolor.jpg', 'outcrop_basecolor.jpg']]
    slope_i = RegularGridInterpolator((zs, xs), gaussian_filter(slope, 1.25)); macro_i = RegularGridInterpolator((zs, xs), np.clip(macro, -2, 2))
    def sample(tex, u, v): return tex[(np.floor(v * tex.shape[0]).astype(int)) % tex.shape[0], (np.floor(u * tex.shape[1]).astype(int)) % tex.shape[1]]
    for row in range(0, atlas_size, 64):
        ax, az = np.meshgrid(np.linspace(xs[0], xs[-1], atlas_size), np.linspace(zs[0], zs[-1], atlas_size)[row:row + 64]); ah = interp((az, ax)); sl = slope_i((az, ax)); mac = macro_i((az, ax)); px = ax + 7 * np.sin(az * .031) + 3 * np.cos(ax * .019); pz = az + 5 * np.sin(ax * .024)
        grass = sample(scans[0], px / 21, pz / 21); gravel = sample(scans[1], px / 7.3, pz / 7.3)
        mix = np.clip(.30 + .22 * np.sin(ax * .008 + np.cos(az * .023)) + .13 * mac, .08, .83)[:, :, None]; ground = grass * (1 - mix) + gravel * mix
        rock = sample(scans[2], (px + pz * .5) / 13, -ah / 10) * .60 + gravel.mean(axis=2, keepdims=True) * .4
        w = np.clip((sl - .34) / .73, 0, 1); w = (w * w * (3 - 2 * w))[:, :, None]; shade = (.92 + .072 * mac + .033 * np.sin(ax * .003 - az * .002))[:, :, None]
        rgb = (ground * (1 - w) + rock * w) * shade; atlas[row:row + 64] = np.clip(rgb, 0, 255).astype('uint8')
    Image.fromarray(atlas).save(textures / 'regional_ground_atlas.jpg', quality=94)
    model.material('Blended_geographic_ground', [1, 1, 1], .96, textures / 'regional_ground_atlas.jpg', textures / 'Sahyadri_ground_normal.jpg', textures / 'Sahyadri_ground_orm.jpg')
    ground_material = model.doc['materials'][-1]; texture_scale = {'KHR_texture_transform': {'scale': [extent[0] / 22, extent[1] / 22]}}
    ground_material['normalTexture']['extensions'] = texture_scale; ground_material['normalTexture']['scale'] = .32
    ground_material['pbrMetallicRoughness']['metallicRoughnessTexture']['extensions'] = texture_scale; ground_material['occlusionTexture']['extensions'] = texture_scale
    model.doc['extensionsUsed'] = ['KHR_texture_transform']
    terrain.parts['Blended_geographic_ground'] = [np.stack([X, H, Z], -1).reshape(-1, 3), norm.reshape(-1, 3), np.stack([(X - xs[0]) / (xs[-1] - xs[0]), (Z - zs[0]) / (zs[-1] - zs[0])], -1).reshape(-1, 2), tris.ravel()]
    model.node('DEM_terrain_8m_sampling', land, mesh=model.mesh('Terrain_full_extent', terrain), extras={'source': terrain_source, 'terrainExtentMetres': list(extent)})

    # A second, coarse DEM ring preserves the real mountain skyline at the saved viewpoints.
    # The grid is densified along the detailed DEM boundary (all 8 m xs/zs values) so both
    # surfaces share every boundary vertex; without this, 128 m chord segments left visible
    # T-junction slivers where the terrain dipped below the straight edge.
    fx = np.unique(np.r_[np.arange(-12800, 12801, 128), xs]); fz = np.unique(np.r_[np.arange(-12800, 12801, 128), zs])
    FX, FZ = np.meshgrid(fx, fz); FH = horizon(FX, FZ); edge_dist = np.maximum(np.maximum(xs[0] - FX, FX - xs[-1]), np.maximum(zs[0] - FZ, FZ - zs[-1])); blend = np.clip(1 - edge_dist / 170, 0, 1)
    FH = FH * (1 - blend) + interp((np.clip(FZ, zs[0], zs[-1]), np.clip(FX, xs[0], xs[-1]))) * blend
    hz, hx = np.gradient(FH, fz, fx); hn = np.stack([-hx, np.ones_like(FH), -hz], -1); hn /= np.linalg.norm(hn, axis=2, keepdims=True)
    far = Geometry(); f = np.arange(FH.size).reshape(FH.shape)[:-1, :-1].ravel(); ff = np.stack([f, f + len(fx), f + 1, f + 1, f + len(fx), f + len(fx) + 1], 1).reshape(-1, 3)
    cx = FX.ravel()[ff].mean(axis=1); cz = FZ.ravel()[ff].mean(axis=1); ff = ff[(cx < xs[0]) | (cx > xs[-1]) | (cz < zs[0]) | (cz > zs[-1])]
    model.material('Distant_ridgelines', [.222, .244, .169], 1)
    far.parts['Distant_ridgelines'] = [np.stack([FX, FH, FZ], -1).reshape(-1, 3), hn.reshape(-1, 3), np.zeros((FH.size, 2)), ff.ravel()]; fcol = np.clip(.63 + .13 * np.sin(FX * .0008 + FZ * .0006) + .06 * np.cos(FX * .003), .37, .88); far.colors['Distant_ridgelines'] = np.stack([fcol * .83, fcol, fcol * .88], -1).reshape(-1, 3)
    edge = Geometry()
    for pts in [[(x, zs[0]) for x in xs], [(x, zs[-1]) for x in reversed(xs)], [(xs[-1], z) for z in zs], [(xs[0], z) for z in reversed(zs)]]:
        for a, b in zip(pts, pts[1:]):
            ha, hb = height(*a), height(*b); edge.face('outcrop', [(a[0], ha, a[1]), (b[0], hb, b[1]), (b[0], hb - 45, b[1]), (a[0], ha - 45, a[1])], 9)
    model.node('Terrain_transition_skirt', land, mesh=model.mesh('Context_join', edge))
    model.node('Distant_Sahyadri_DEM_25km', land, mesh=model.mesh('Regional_horizon', far), extras={'source': horizon_source, 'contextExtentMetres': [25600, 25600]})
