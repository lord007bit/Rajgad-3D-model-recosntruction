"""Build a self-contained, evidence-graded Rajgad environment and its inventory."""
import csv, json, math, random, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter, maximum_filter, distance_transform_edt
from shapely import contains_xy
from shapely.geometry import Point, Polygon, LineString
from geography import *
from materials import register_materials
import ground
from construction import Fortworks, canopy, footrect
from mesh import Geometry, Model

random.seed(1674);rng=np.random.default_rng(1674)
model=Model()
sections=['Padmavati Machi','Sanjeevani Machi','Suvela Machi','Balekilla']
groups={s:model.node(f'{i+1:02d}_{s.replace(" ","_")}',0) for i,s in enumerate(sections)}
land=model.node('00_Sahyadri_Terrain',0)
fw=Fortworks(model,groups,land);register=fw.register;building=fw.building;inventory=fw.inventory;occupied=fw.occupied
TEXTURES=OUT/'textures'
register_materials(model,TEXTURES)

print('Building sampled topography...',flush=True)
xs=np.arange(-1640,1641,8.);zs=np.arange(-1152,1153,8.);X,Z=np.meshgrid(xs,zs);H=elevation(X,Z)
# Reconstruct local occupation terraces, without exaggerating the mountain's vertical scale.
citmask=contains_xy(citadel.buffer(12),X,Z);crest=np.percentile(H[contains_xy(citadel,X,Z)],89)
site_mask=contains_xy(outline.buffer(12),X,Z);pad_mask=site_mask & (Z < -310)
ridge=maximum_filter(H,size=7);H[site_mask]=H[site_mask]*.45+ridge[site_mask]*.55
pad_base=np.percentile(H[pad_mask & (Z < -450)],67)
pad_profile=np.interp(Z,[-740,-660,-550,-533,-465,-445,-350,-304],[pad_base-7.3,pad_base-7.1,pad_base-6.6,pad_base-.3,pad_base,pad_base+3.6,pad_base+4.1,pad_base+12])
H[pad_mask]=pad_profile[pad_mask]
rim=distance_transform_edt(~citmask)*8;skirt=(rim>0)&(rim<40)
H[skirt]=np.minimum(H[skirt],crest-33*np.exp(-rim[skirt]/29))
H[citmask]=crest+.011*X[citmask]+.006*Z[citmask]
H=gaussian_filter(H,.62)
for key,(pts,t) in ways.items():
    if key=='1056222955' or not ('building' in t or t.get('historic')=='ruins'):continue
    poly=Polygon(pts).buffer(3.2);m=contains_xy(poly,X,Z)
    if m.any():H[m]=np.median(H[m])
graded=RegularGridInterpolator((zs,xs),H.copy(),bounds_error=False,fill_value=None)
waterways={k:v for k,v in ways.items() if v[1].get('natural')=='water'}
water_levels={}
for key,(pts,t) in waterways.items():
    poly=Polygon(pts).buffer(0)
    if poly.is_empty or not outline.buffer(35).contains(poly.centroid):continue
    xx,zz=poly.centroid.coords[0];level=float(np.median(graded([(b,a) for a,b in pts])))
    water_levels[key]=level;H[contains_xy(poly.buffer(1.5),X,Z)]=level-1.2

interp=RegularGridInterpolator((zs,xs),H,bounds_error=False,fill_value=None)
def height(x,z):return float(interp([[z,x]])[0])
def heights(points):
    p=np.asarray(points);return interp(np.stack([p[:,1],p[:,0]],axis=1))
fw.set_terrain(height,heights)

ground.emit_terrain(model,land,xs,zs,X,Z,H,interp,height,TEXTURES,SOURCE,(3280,2304),horizon_elevation,rng,
    'Mapzen Terrain Tiles / SRTM, approximately 30 m native source. 8 m grid is interpolation, not survey accuracy.',
    'Mapzen terrain tiles, zoom 11, 128 m context grid')

print('Reconstructing contour walls and gateways...',flush=True)
gates=[]
for e in osm.findall('node'):
    t=tags(e);name=t.get('name','')
    if t.get('historic')=='city_gate' or name.startswith('Alu Dharwaja'):
        label={'Gunjawane Darwaja':'Gunjavane Darwaja','Mahadarwaja':'Pali Darwaja','Balekilla maha darwaja':'Balekilla Maha Darwaja'}.get(name,'Alu Darwaja')
        px,pz=nodes[e.get('id')];sec='Balekilla' if 'Balekilla' in label else ('Sanjeevani Machi' if 'Alu' in label else 'Padmavati Machi')
        boundary=citadel.exterior if sec=='Balekilla' else outline.exterior
        distance=boundary.project(Point(px,pz));pt=boundary.interpolate(distance);p1=boundary.interpolate(max(0,distance-2));p2=boundary.interpolate(distance+2)
        # Snap only the reconstructed gate to its enclosing wall; retain source in inventory.
        gates.append((label,pt.x,pt.y,math.atan2(p2.y-p1.y,p2.x-p1.x),sec,e.get('id')))

WALL_DESC='Continuous coursed-basalt walls, wall walks and parapets. Alignment follows the mapped envelope; wall section and merlon rhythm are inferred.'
fw.wallcourse(list(outline.exterior.coords),'Mountain-edge curtain wall',region,gates,'Patil et al., Fig. 8',WALL_DESC)
inner=outline.buffer(-6.,join_style='round');inner=max(inner.geoms,key=lambda p:p.area) if inner.geom_type=='MultiPolygon' else inner
fw.wallcourse(list(inner.exterior.coords),'Chilkhati inner wall',region,gates,'Patil et al., Fig. 8',WALL_DESC,width=2.5,height=4,accept=lambda x,z,sec: sec=='Sanjeevani Machi' and x<=-390)
fw.wallcourse(list(citadel.exterior.coords),'Citadel enclosure',region,gates,'Patil et al., Fig. 8; OSM 1569578752',WALL_DESC,section='Balekilla')

for name,px,pz,sec,r in [('North bastion',561,137,sections[0],5.2),('Padmavati east bastion',620,167,sections[0],5.6),('Pali gate bastion',492,294,sections[0],5.5),('Chilkhati bastion I',298,466,sections[1],6),('Chilkhati bastion II',272,499,sections[1],5.2),('Chilkhati bastion III',249,520,sections[1],5.6),('Ridge watch bastion',208,547,sections[1],5.2),('Lower bastion I',145,594,sections[1],5.2),('Lower bastion II',122,615,sections[1],4.7),('Sanjeevani terminal bastion',49,684,sections[1],6.8),('Kaleshwari bastion',706,704,sections[2],6.6),('Suvela chilkhati bastion',860,630,sections[2],6.1),('Eastern bastion',1043,663,sections[2],5.8)]:
    px,pz=survey_point(px,pz);fw.bastion(name,px,pz,sec,r,'Patil et al., Figs. 8-9')
for i,(px,pz) in enumerate([(-25,-202),(-143,-31),(120,94)]):fw.bastion(['Citadel north bastion','Citadel west bastion','Citadel east bastion'][i],px,pz,'Balekilla',6.1,'Patil et al., Fig. 9; OSM enclosure')

for label,x,z,ang,sec,osm_id in gates:
    fw.gateway(label,x,z,ang,sec,f'OpenStreetMap node {osm_id}; Patil et al., Fig. 9','Mapped feature')

print('Building roofs, courtyards, water systems and residential fabric...',flush=True)

for key,(points,t) in ways.items():
    if key not in water_levels:continue
    poly=Polygon(points).buffer(0);x,z=poly.centroid.coords[0];level=water_levels[key]+.22;sec=region(x,z)
    if citadel.contains(poly.centroid):sec='Balekilla'
    g=fw.cistern(points,level)
    name=t.get('name',f'Rock-cut cistern {key[-3:]}');name={'Padmavati Talav':'Padmavati Lake','Chandra lake':'Chandra Tale'}.get(name,name)
    register(name,sec,'Water system','Mapped feature',f'OpenStreetMap way {key}','Reservoir outline follows the mapped water body. Water level, lining and coping stones are reconstructed.',g);occupied.append(poly.buffer(5))

name_map={'daru gola kotahr':'Basalt storehouse','Kacheri Rajgad':'Administrative kacheri','Stores':'Grain store','Killedar Office':'Killedar residence','Padmavati Devi Temple':'Padmavati Temple','Brahmeshwar temple':'Brahmeshwar Temple','Janani mata temple':'Janani Temple'}
for key,(points,t) in ways.items():
    if key=='1056222955' or len(points)<4:continue
    if not ('building' in t or t.get('historic')=='ruins'):continue
    poly=Polygon(points).buffer(0)
    if poly.is_empty:continue
    x,z,w,d,ang=footrect(poly);sec='Balekilla' if citadel.buffer(3).contains(poly.centroid) else region(x,z);name=name_map.get(t.get('name'),t.get('name',f'Foundation hall {key[-3:]}'))
    if key=='1056222956':
        g=Geometry();h=height(x,z)+.2;g.box('basalt',x,h-.65,z,w,.65,d,ang,3.5);register('Rajwada courtyard',sec,'Courtyard','Mapped feature',f'OpenStreetMap way {key}','Wada court placed on the mapped palace enclosure. The division into timber ranges is interpretive.',g)
        for i,(u,v,ww,dd,rotate) in enumerate([(0,-d/2+4,w,7,0),(0,d/2-4,w,7,0),(-w/2+4,0,d-16,7,math.pi/2),(w/2-4,0,d-16,7,math.pi/2)]):
            xx=x+u*math.cos(ang)-v*math.sin(ang);zz=z+u*math.sin(ang)+v*math.cos(ang)
            building(['Rajwada audience range','Rajwada residential range','Rajwada service range','Rajwada gallery'][i],sec,xx,zz,ww,dd,ang+rotate,'Typological',f'OSM {key}; inferred courtyard ranges','Royal residence',ht=3.8)
        occupied.append(poly.buffer(2));continue
    temple=t.get('amenity')=='place_of_worship';kind='Temple' if temple else ('Storehouse' if name in ['Grain store','Basalt storehouse'] else ('Administration' if 'kacheri' in name or 'Killedar' in name else 'Residence'))
    building(name,sec,x,z,max(w,3),max(d,2.5),ang,'Mapped feature',f'OpenStreetMap way {key}',kind,temple,3.5 if temple else 3.1)

# Additional survey-attested activities are represented by regional building types.
for name,px,pz,sec,w,d,ang,kind in [('Sanjeevani sadar',328,483,sections[1],14,6,-.3,'Administration'),('Suvela sadar',803,611,sections[2],13,5.8,.3,'Administration'),('Sardar wada',828,619,sections[2],15,7,.3,'Residence'),('Hanuman shrine',782,605,sections[2],6,4.6,.4,'Temple'),('Bhagirathi shrine',731,675,sections[2],7,4.4,.2,'Temple')]:
    px,pz=survey_point(px,pz);building(name,sec,px,pz,w,d,ang,'Plan-derived','Patil et al., Fig. 9; approximate figure location',kind,kind=='Temple')

for i,(x,z,w,d,ang,name) in enumerate([(85,-717,12,6,.1,'Residential quarter'),(108,-713,12,6,.1,'Residential quarter'),(130,-691,12,6,.1,'Residential quarter'),(12,-626,10,5.5,.1,'Garrison quarter'),(11,-608,10,5.5,.1,'Garrison quarter'),(29,-710,9,5.5,-.2,'Guard residence'),(75,-385,13,6,.2,'Grain store'),(-43,-48,15,6,-.2,'Royal service range'),(-66,-70,10,5.5,.15,'Timber audience hall'),(-38,-120,8,5.5,-.35,'Watch post'),(-898,410,7.5,4.8,-.5,'Ridge guard post'),(543,418,7.5,4.8,.21,'Watch post'),(-568,184,11,6,-.4,'Garrison quarter')]):
    centre=Point(x,z)
    if not outline.contains(centre) or any(p.distance(centre)<4 for p in occupied):continue
    building(f'{name} {i+1:02d}',region(x,z),x,z,w,d,ang,'Typological','Indicative placement; Deccan timber-and-masonry building type','Storehouse' if 'store' in name else 'Residence')

candidate_paths=[LineString(ways[key][0]) for key in ['772034047','868208162','1151102843','1450009813','1450009815','1565104363']]
for sec,limits,count in [('Padmavati Machi',(16,184,-690,-363),20),('Balekilla',(-121,51,-161,22),9),('Sanjeevani Machi',(-610,-270,43,206),5),('Suvela Machi',(420,780,406,549),5)]:
    placed=0;zone=(citadel if sec=='Balekilla' else outline).buffer(-9);x0,x1,z0,z1=limits
    for attempt in range(800):
        if placed>=count:break
        x=random.uniform(x0,x1);z=random.uniform(z0,z1);pt=Point(x,z)
        if not zone.contains(pt) or zone.boundary.distance(pt)<7 or any(poly.distance(pt)<6.1 for poly in occupied) or any(path.distance(pt)<6 for path in candidate_paths):continue
        if abs(height(x+5,z)-height(x-5,z))>2.5 or abs(height(x,z+3)-height(x,z-3))>1.7:continue
        label=['Residential range','Garrison quarter','Household store','Service hall'][placed%4]
        building(f'{label} {placed+1:02d}',sec,x,z,[11.5,13.2,8.6,10.8][placed%4],[5.1,5.8,4.4,5.1][placed%4],.12+(placed%2)*math.pi/2,'Typological','Regional building type; position and quantity are interpretive','Storehouse' if placed%4==2 else 'Residence');placed+=1

fw.pennant(-24,-85,11,'Balekilla',groups['Balekilla']);fw.pennant(45,-543,8,'Padmavati Machi',groups['Padmavati Machi'])

rock=Geometry();x,z=nodes['14251347888'];y=height(x,z)+5.5
for i in range(26):
    a,b=i*math.tau/26,(i+1)*math.tau/26
    def ring(t,inner,side):
        r=(1+.10*math.sin(t*7)+.06*math.cos(t*3));return(x+math.cos(t)*(2.1 if inner else 15)*r,y+math.sin(t)*(1.7 if inner else 9)*r,z+side*(2.6+.5*math.cos(t*5)))
    for s in [-1,1]:rock.face('outcrop',[ring(a,True,s),ring(b,True,s),ring(b,False,s),ring(a,False,s)] if s<0 else [ring(a,False,s),ring(b,False,s),ring(b,True,s),ring(a,True,s)],4)
    rock.face('outcrop',[ring(a,True,-1),ring(a,True,1),ring(b,True,1),ring(b,True,-1)],4)
    rock.face('outcrop',[ring(b,False,-1),ring(b,False,1),ring(a,False,1),ring(a,False,-1)],4)
register('Nedhe rock window','Suvela Machi','Rock formation','Mapped feature','OpenStreetMap node 14251347888; Maharashtra Tourism','Natural basalt aperture with a true through-opening. Shape is interpreted, not a photogrammetric scan.',rock)

paths=defaultdict(Geometry);path_lines=[]
for key in ['772034047','868208162','1151102843','1450009813','1450009815','1565104363','1390919395']:
    pts=ways[key][0];path_lines.append(LineString(pts))
    for a,b in zip(pts,pts[1:]):
        length=math.dist(a,b)
        if length<.1:continue
        n=max(1,math.ceil(length/3));ps=np.linspace(a,b,n+1)
        for aa,bb in zip(ps,ps[1:]):
            xx,zz=(aa+bb)/2
            if not outline.buffer(5).contains(Point(xx,zz)):continue
            vx,vz=bb-aa;ln=math.hypot(vx,vz);nx,nz=-vz/ln*1.06,vx/ln*1.06;sec=region(xx,zz);ha,hb=height(*aa),height(*bb);g=paths[sec]
            if abs(hb-ha)/ln>.38:
                count=max(1,min(14,math.ceil(abs(ha-hb)/.22)))
                for j in range(count):
                    tt=(j+.5)/count;g.box('basalt',aa[0]+vx*tt,ha+(hb-ha)*tt-.17,aa[1]+vz*tt,ln/count+.04,.45,2.15,math.atan2(vz,vx),3)
            else:g.face('Walkway_earth',[(aa[0]+nx,ha+.13,aa[1]+nz),(bb[0]+nx,hb+.13,bb[1]+nz),(bb[0]-nx,hb+.13,bb[1]-nz),(aa[0]-nx,ha+.13,aa[1]-nz)],up=True)
for sec,g in paths.items():register('Ridge paths and stone stairs',sec,'Circulation','Plan-derived','OpenStreetMap paths; historic alignment is not independently confirmed','Walkable-width surface ribbons and individual treads on steep sections. Modern trail traces provide approximate connections.',g)

print('Finishing native vegetation and embedded asset...',flush=True)
foliage=Geometry()
groves=[(random.uniform(-1520,1520),random.uniform(-1050,1050),random.uniform(9,29)) for _ in range(69)]
for i in range(1430):
    if i>390:
        cx,cz,spread=random.choice(groves);x=random.gauss(cx,spread);z=random.gauss(cz,spread)
    else:x=random.uniform(-1500,1500);z=random.uniform(-1050,1050)
    p=Point(x,z)
    if citadel.buffer(8).contains(p) or any(q.contains(p) for q in occupied) or outline.exterior.distance(p)<9:continue
    if outline.contains(p) and random.random()<.83:continue
    if any(line.distance(p)<4.5 for line in path_lines):continue
    h=height(x,z);s=random.uniform(.7,1.55);foliage.frustum('teak',x,h-.25,z,.25*s,.13*s,3.4*s,6)
    for k in range(3):canopy(foliage,x+random.uniform(-1.4,1.4)*s,h+1.8*s,z+random.uniform(-1.2,1.2)*s,random.uniform(1.8,2.6)*s,random.uniform(2.3,3.7)*s,random.choice(['Leaf_olive','Leaf_acacia','Leaf_sunlit']))
model.node('Dry_deciduous_woodland_batched',land,mesh=model.mesh('Sahyadri_tree_canopies',foliage))
garden=Geometry();count=0
for attempt in range(850):
    if count>=35:break
    x=random.uniform(-145,178);z=random.uniform(-675,45);p=Point(x,z)
    if not (citadel.buffer(-10).contains(p) or (z < -325 and outline.buffer(-8).contains(p))) or any(poly.distance(p)<3 for poly in occupied) or any(line.distance(p)<3.8 for line in path_lines):continue
    h=height(x,z);scale=random.uniform(.8,1.7);garden.frustum('teak',x,h-.2,z,.28*scale,.17*scale,4.2*scale,7)
    for j in range(5):canopy(garden,x+random.uniform(-1.75,1.75)*scale,h+2.2*scale,z+random.uniform(-1.75,1.75)*scale,2.4*scale,3.1*scale,random.choice(['Leaf_olive','Leaf_acacia','Leaf_sunlit']))
    count+=1
model.node('Courtyard_shade_trees',land,mesh=model.mesh('Indicative_shade_groves',garden))

targets=[]
for label,x,z,offset in [('Fort overview',-50,-15,[824,616,-1980]),('Padmavati Machi',63,-552,[113,83,-172]),('Sanjeevani Machi',-826,341,[-149,102,150]),('Suvela Machi',817,457,[132,82,164]),('Balekilla',-13,-42,[134,102,159])]:
    y=height(x,z);targets.append({'name':label,'target':[x,y+4,z],'position':[x+offset[0],y+offset[1],z+offset[2]]})
    eye=np.array(targets[-1]['position']);target=np.array(targets[-1]['target']);back=(eye-target)/np.linalg.norm(eye-target);right=np.cross([0,1,0],back);right/=np.linalg.norm(right);up=np.cross(back,right)
    mat=np.eye(4);mat[:3,0]=right;mat[:3,1]=up;mat[:3,2]=back;mat[:3,3]=eye
    cam=len(model.doc.setdefault('cameras',[]));model.doc['cameras'].append({'name':label,'type':'perspective','perspective':{'yfov':.61,'znear':.3,'zfar':11000}});model.node(f'Camera_{label.replace(" ","_")}',0,camera=cam,matrix=mat.T.ravel().tolist())

dest=OUT/'rajgad_fort_historical.glb';model.write(dest)
doc=model.doc;acs=doc['accessors'];counts=[sum(acs[p['indices']]['count']//3 for p in m['primitives']) for m in doc['meshes']];rendered=sum(counts[n['mesh']] for n in doc['nodes'] if 'mesh' in n)
stats={'filename':dest.name,'version':'1.0','sizeBytes':dest.stat().st_size,'triangles':rendered,'storedTriangles':sum(counts),'vertices':sum(acs[p['attributes']['POSITION']]['count'] for m in doc['meshes'] for p in m['primitives']),'meshes':len(doc['meshes']),'nodes':len(doc['nodes']),'materials':len(doc['materials']),'embeddedTextures':len(doc['textures']),'inventoryEntries':len(inventory),'extentMetres':[3280,2304],'sampleSpacingMetres':8,'sourceResolutionMetresApprox':30,'altitudeDatumMetres':DATUM,'elevationRangeMetres':[round(float(H.min()+DATUM),2),round(float(H.max()+DATUM),2)],'units':'metres','cameras':targets,'sectionCounts':{s:sum(1 for row in inventory if row['section']==s) for s in sections}}
stats['contextExtentMetres']=[25600,25600];stats['contextGridMetres']=128
(OUT/'model-statistics.json').write_text(json.dumps(stats,indent=2));(OUT/'structure-inventory.json').write_text(json.dumps(inventory,indent=2));
with (OUT/'structure-inventory.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=inventory[0].keys());writer.writeheader();writer.writerows(inventory)
with zipfile.ZipFile(OUT/'rajgad-pbr-textures.zip','w',zipfile.ZIP_DEFLATED) as f:
    for path in TEXTURES.iterdir():f.write(path,'textures/'+path.name)
print(json.dumps({k:v for k,v in stats.items() if k!='cameras'},indent=2),flush=True)