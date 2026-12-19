"""Local metric coordinates and reference-plan digitisation for Rajgad."""
from pathlib import Path
import math
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'research/source'
OUT = ROOT / 'public/assets'
OUT.mkdir(parents=True, exist_ok=True)
LAT, LON, DATUM = 18.2455, 73.6825, 700.0
MX, MZ = 111320 * math.cos(math.radians(LAT)), 110700.0
osm = ET.parse(SOURCE / 'rajgad.osm').getroot()

def local(lon, lat):
    return ((lon - LON) * MX, (LAT - lat) * MZ)

nodes = {e.get('id'): local(float(e.get('lon')), float(e.get('lat'))) for e in osm.findall('node')}
def tags(e):
    return {t.get('k'): t.get('v') for t in e.findall('tag')}
ways = {e.get('id'): ([nodes[n.get('ref')] for n in e.findall('nd')], tags(e)) for e in osm.findall('way')}
citadel = Polygon(ways['1569578752'][0])

# Digitised from the published outline, not the authors' raw survey dataset.
outline_px = [(42,686),(45,678),(66,667),(86,645),(120,621),(123,613),(140,604),(142,594),(152,590),(163,590),(180,568),(197,549),(208,547),(225,543),(242,540),(249,520),(262,516),(273,499),(289,486),(298,466),(325,458),(345,452),(356,463),(376,467),(396,461),(416,449),(441,433),(453,415),(468,402),(471,382),(485,374),(490,357),(505,345),(507,321),(515,311),(509,301),(492,294),(469,291),(483,284),(499,287),(515,274),(524,258),(532,239),(535,217),(538,205),(537,181),(547,168),(542,157),(553,148),(561,137),(580,145),(594,155),(620,167),(611,179),(597,191),(589,207),(578,222),(565,250),(556,264),(554,286),(558,305),(564,322),(558,327),(557,344),(566,356),(579,367),(584,380),(597,396),(608,393),(614,399),(605,406),(603,424),(605,452),(611,479),(622,494),(642,508),(663,523),(682,538),(698,548),(716,556),(732,568),(754,577),(781,582),(797,594),(823,607),(842,616),(861,626),(888,632),(908,633),(926,636),(943,635),(958,641),(979,645),(1002,653),(1023,658),(1048,664),(1048,668),(1021,663),(997,656),(979,651),(962,647),(942,642),(925,643),(906,641),(884,638),(867,633),(851,636),(832,640),(809,644),(789,650),(771,660),(754,676),(747,694),(738,702),(722,698),(706,708),(704,683),(697,656),(688,640),(680,613),(672,592),(657,574),(642,564),(624,549),(607,539),(582,527),(560,523),(540,525),(537,505),(527,494),(504,489),(483,486),(466,488),(449,481),(431,478),(410,483),(393,492),(375,501),(377,517),(365,521),(349,517),(331,522),(319,523),(299,537),(282,544),(275,554),(257,560),(241,558),(237,565),(219,565),(197,570),(179,579),(167,597),(153,606),(145,615),(131,617),(116,634),(98,642),(77,662),(59,681),(53,690)]

def survey_point(x, y):
    # Figure 8's graticule is very slightly rotated relative to the page.
    lon = 73.675 + (x + .0074 * (y - 28) - 195.5) * (.008333333 / 374.5)
    lat = 18.25 - (y - 220 - .0068 * (x - 24)) * (.008333333 / 393.5)
    return local(lon, lat)

outline = Polygon([survey_point(*p) for p in outline_px]).buffer(0)
tiles = {}
for file in (SOURCE / 'elevation').glob('*.png'):
    _, x, y = map(int, file.stem.split('_'))
    rgb = np.asarray(Image.open(file).convert('RGB'), dtype=float)
    tiles[(x,y)] = rgb[:,:,0] * 256 + rgb[:,:,1] + rgb[:,:,2] / 256 - 32768
tx, ty = min(k[0] for k in tiles), min(k[1] for k in tiles)
mosaic = np.block([[tiles[(x,y)] for x in range(tx, max(k[0] for k in tiles)+1)] for y in range(ty, max(k[1] for k in tiles)+1)])
def elevation(x, z):
    x, z = np.broadcast_arrays(np.asarray(x), np.asarray(z))
    lon, lat = LON + x/MX, LAT - z/MZ
    px = ((lon + 180) / 360 * 16384 - tx) * 256 - .5
    py = ((1 - np.arcsinh(np.tan(np.radians(lat)))/np.pi)/2 * 16384 - ty) * 256 - .5
    h = map_coordinates(mosaic, [py.ravel(),px.ravel()], order=1, mode='nearest').reshape(x.shape) - DATUM
    return float(h) if h.ndim == 0 else h

def region(x,z):
    return 'Padmavati Machi' if z < -215 else ('Sanjeevani Machi' if x < -190 else ('Suvela Machi' if x > 140 or z > 180 else 'Balekilla'))

def horizon_elevation(x,z):
    tiles={}
    for path in (SOURCE/'horizon').glob('*.png'):
        _,xx,yy=map(int,path.stem.split('_'));rgb=np.asarray(Image.open(path).convert('RGB'),dtype=float)
        tiles[xx,yy]=rgb[:,:,0]*256+rgb[:,:,1]+rgb[:,:,2]/256-32768
    x0,y0=min(k[0] for k in tiles),min(k[1] for k in tiles)
    image=np.block([[tiles[(xx,yy)] for xx in range(x0,max(k[0] for k in tiles)+1)] for yy in range(y0,max(k[1] for k in tiles)+1)])
    px=((LON+x/MX+180)/360*2048-x0)*256-.5;py=((1-np.arcsinh(np.tan(np.radians(LAT-z/MZ)))/np.pi)/2*2048-y0)*256-.5
    return map_coordinates(image,[py.ravel(),px.ravel()],order=1,mode='nearest').reshape(x.shape)-DATUM