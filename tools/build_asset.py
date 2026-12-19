"""Build a self-contained, evidence-graded Rajgad environment and its inventory."""
import csv, json, math, random, zipfile, shutil
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter, maximum_filter, distance_transform_edt
from shapely import contains_xy
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import triangulate
from geography import *
from materials import TEXTURES, generate_materials
from mesh import Geometry, Model

random.seed(1674);rng=np.random.default_rng(1674)
model=Model(); inventory=[]; occupied=[]
sections=['Padmavati Machi','Sanjeevani Machi','Suvela Machi','Balekilla']
groups={s:model.node(f'{i+1:02d}_{s.replace(" ","_")}',0) for i,s in enumerate(sections)}
land=model.node('00_Sahyadri_Terrain',0)
for key in generate_materials():
    model.material(key,[1,1,1],1,TEXTURES/f'{key}_basecolor.jpg',TEXTURES/f'{key}_normal.png',TEXTURES/f'{key}_orm.jpg')
model.material('Reservoir_water',[.043,.145,.12],.24,metal=.1)
model.material('Walkway_earth',[.37,.268,.14],.99)
model.material('Saffron_cloth',[.86,.24,.034],1)
model.material('Iron_fittings',[.07,.065,.05],.64,metal=.65)
model.material('Leaf_olive',[.165,.202,.074],1)
model.material('Leaf_acacia',[.105,.155,.057],1)
model.material('Leaf_sunlit',[.225,.234,.085],1)

def register(name,sec,kind,grade,source,desc,g=None,mesh=None,**kwargs):
    code=f'RG-{len(inventory)+1:03d}'
    if g is not None: mesh=model.mesh(name,g)
    node=model.node(f'{code}_{name.replace(" ","_")}',groups.get(sec,land),mesh=mesh,extras={'inventoryId':code,'evidence':grade,'reference':source},**kwargs)
    inventory.append({'id':code,'name':name,'section':sec,'category':kind,'evidence':grade,'source':source,'description':desc,'node':node})
    return node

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

for name,source in [('Sahyadri_ground','aerial_grass_rock'),('Ridge_gravel','rocky_terrain_02')]:
    raw=np.asarray(Image.open(SOURCE/'materials'/f'{source}_Diffuse.jpg').convert('RGB'),dtype=float)
    luminance=raw.mean(axis=2,keepdims=True);raw=raw*.73+luminance*.27
    Image.fromarray(np.clip(raw*np.array([1.07,1.0,.91]),0,255).astype('uint8')).save(TEXTURES/f'{name}_basecolor.jpg',quality=93)
    shutil.copyfile(SOURCE/'materials'/f'{source}_nor_gl.jpg',TEXTURES/f'{name}_normal.jpg')
    rough=np.asarray(Image.open(SOURCE/'materials'/f'{source}_Rough.jpg').convert('L'));orm=np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],-1);Image.fromarray(orm).save(TEXTURES/f'{name}_orm.jpg',quality=90)
(TEXTURES/'sahyadri_terrain_basecolor.jpg').unlink(missing_ok=True)
ghx,ghz=np.gradient(H,8.,8.);norm=np.stack([-ghz,np.ones_like(H),-ghx],-1);norm/=np.linalg.norm(norm,axis=2,keepdims=True)
base=np.arange(H.size).reshape(H.shape);a=base[:-1,:-1].ravel();b=a+1;c=a+len(xs);d=c+1
slope=np.sqrt(ghx**2+ghz**2);noise=rng.normal(size=H.shape);macro=gaussian_filter(noise,3.2);macro=macro/(macro.std()+.0001)
col=np.clip(.76+macro*.095, .45,1);colors=np.stack([col,col*(.96+.025*np.sin(X/61)),col*.90],-1)
terrain=Geometry();tris=np.stack([a,c,b,b,c,d],1).reshape(-1,3);s=slope.ravel()[tris].mean(axis=1)
atlas_size=4096;atlas=np.empty((atlas_size,atlas_size,3),dtype='uint8')
scans=[np.asarray(Image.open(TEXTURES/n).convert('RGB'),dtype='float32') for n in ['Sahyadri_ground_basecolor.jpg','Ridge_gravel_basecolor.jpg','outcrop_basecolor.jpg']]
slope_i=RegularGridInterpolator((zs,xs),gaussian_filter(slope,1.25));macro_i=RegularGridInterpolator((zs,xs),np.clip(macro,-2,2))
def sample(tex,u,v):return tex[(np.floor(v*tex.shape[0]).astype(int))%tex.shape[0],(np.floor(u*tex.shape[1]).astype(int))%tex.shape[1]]
for row in range(0,atlas_size,64):
    ax,az=np.meshgrid(np.linspace(xs[0],xs[-1],atlas_size),np.linspace(zs[0],zs[-1],atlas_size)[row:row+64]);ah=interp((az,ax));sl=slope_i((az,ax));mac=macro_i((az,ax));px=ax+7*np.sin(az*.031)+3*np.cos(ax*.019);pz=az+5*np.sin(ax*.024)
    grass=sample(scans[0],px/21,pz/21);gravel=sample(scans[1],px/7.3,pz/7.3)
    mix=np.clip(.30+.22*np.sin(ax*.008+np.cos(az*.023))+.13*mac,.08,.83)[:,:,None];ground=grass*(1-mix)+gravel*mix
    rock=sample(scans[2],(px+pz*.5)/13,-ah/10)*.60+gravel.mean(axis=2,keepdims=True)*.4
    w=np.clip((sl-.34)/.73,0,1);w=(w*w*(3-2*w))[:,:,None];shade=(.92+.072*mac+.033*np.sin(ax*.003-az*.002))[:,:,None]
    rgb=(ground*(1-w)+rock*w)*shade;atlas[row:row+64]=np.clip(rgb,0,255).astype('uint8')
Image.fromarray(atlas).save(TEXTURES/'regional_ground_atlas.jpg',quality=94)
model.material('Blended_geographic_ground',[1,1,1],.96,TEXTURES/'regional_ground_atlas.jpg',TEXTURES/'Sahyadri_ground_normal.jpg',TEXTURES/'Sahyadri_ground_orm.jpg')
ground_material=model.doc['materials'][-1];texture_scale={'KHR_texture_transform':{'scale':[3280/22,2304/22]}}
ground_material['normalTexture']['extensions']=texture_scale;ground_material['normalTexture']['scale']=.32
ground_material['pbrMetallicRoughness']['metallicRoughnessTexture']['extensions']=texture_scale;ground_material['occlusionTexture']['extensions']=texture_scale
model.doc['extensionsUsed']=['KHR_texture_transform']
terrain.parts['Blended_geographic_ground']=[np.stack([X,H,Z],-1).reshape(-1,3),norm.reshape(-1,3),np.stack([(X-xs[0])/(xs[-1]-xs[0]),(Z-zs[0])/(zs[-1]-zs[0])],-1).reshape(-1,2),tris.ravel()]
model.node('DEM_terrain_8m_sampling',land,mesh=model.mesh('Terrain_full_extent',terrain),extras={'source':'Mapzen Terrain Tiles / SRTM, approximately 30 m native source. 8 m grid is interpolation, not survey accuracy.','terrainExtentMetres':[3280,2304]})

# A second, coarse DEM ring preserves the real mountain skyline at the saved viewpoints.
# The grid is densified along the detailed DEM boundary (all 8 m xs/zs values) so both
# surfaces share every boundary vertex; without this, 128 m chord segments left visible
# T-junction slivers where the terrain dipped below the straight edge.
fx=np.unique(np.r_[np.arange(-12800,12801,128),xs]);fz=np.unique(np.r_[np.arange(-12800,12801,128),zs])
FX,FZ=np.meshgrid(fx,fz);FH=horizon_elevation(FX,FZ);edge_dist=np.maximum(np.maximum(xs[0]-FX,FX-xs[-1]),np.maximum(zs[0]-FZ,FZ-zs[-1]));blend=np.clip(1-edge_dist/170,0,1)
FH=FH*(1-blend)+interp((np.clip(FZ,zs[0],zs[-1]),np.clip(FX,xs[0],xs[-1])))*blend
hz,hx=np.gradient(FH,fz,fx);hn=np.stack([-hx,np.ones_like(FH),-hz],-1);hn/=np.linalg.norm(hn,axis=2,keepdims=True)
far=Geometry();f=np.arange(FH.size).reshape(FH.shape)[:-1,:-1].ravel();ff=np.stack([f,f+len(fx),f+1,f+1,f+len(fx),f+len(fx)+1],1).reshape(-1,3)
cx=FX.ravel()[ff].mean(axis=1);cz=FZ.ravel()[ff].mean(axis=1);ff=ff[(cx<xs[0])|(cx>xs[-1])|(cz<zs[0])|(cz>zs[-1])]
model.material('Distant_ridgelines',[.222,.244,.169],1)
far.parts['Distant_ridgelines']=[np.stack([FX,FH,FZ],-1).reshape(-1,3),hn.reshape(-1,3),np.zeros((FH.size,2)),ff.ravel()];fcol=np.clip(.63+.13*np.sin(FX*.0008+FZ*.0006)+.06*np.cos(FX*.003),.37,.88);far.colors['Distant_ridgelines']=np.stack([fcol*.83,fcol,fcol*.88],-1).reshape(-1,3)
edge=Geometry()
for pts in [[(x,zs[0]) for x in xs],[(x,zs[-1]) for x in reversed(xs)],[(xs[-1],z) for z in zs],[(xs[0],z) for z in reversed(zs)]]:
    for a,b in zip(pts,pts[1:]):
        ha,hb=height(*a),height(*b);edge.face('outcrop',[(a[0],ha,a[1]),(b[0],hb,b[1]),(b[0],hb-45,b[1]),(a[0],ha-45,a[1])],9)
model.node('Terrain_transition_skirt',land,mesh=model.mesh('Context_join',edge))
model.node('Distant_Sahyadri_DEM_25km',land,mesh=model.mesh('Regional_horizon',far),extras={'source':'Mapzen terrain tiles, zoom 11, 128 m context grid','contextExtentMetres':[25600,25600]})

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

def wall(g,a,b,w=2.65,h=4.8,parapet=True):
    dx,dz=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dz)
    if length<.1:return
    nx,nz=-dz/length,dx/length;ha,hb=height(*a),height(*b)
    def v(p,k,y,el):return(p[0]+k*nx,el+y,p[1]+k*nz)
    depth=max(3.3,ha-min(height(a[0]+nx*w/2,a[1]+nz*w/2),height(a[0]-nx*w/2,a[1]-nz*w/2))+1.6,hb-min(height(b[0]+nx*w/2,b[1]+nz*w/2),height(b[0]-nx*w/2,b[1]-nz*w/2))+1.6)
    for low,top,lo,hi in [(-depth,h,-w/2,w/2),*([(h,h+1.05,-w/2,-w/2+.53),(h,h+.65,w/2-.46,w/2)] if parapet else [])]:
        A=v(a,lo,low,ha);B=v(b,lo,low,hb);C=v(b,hi,low,hb);D=v(a,hi,low,ha)
        E=v(a,lo,top,ha);F=v(b,lo,top,hb);G=v(b,hi,top,hb);I=v(a,hi,top,ha)
        for face in [[A,E,F,B],[B,F,G,C],[C,G,I,D],[D,I,E,A]]:g.face('basalt',face,3)
        g.face('basalt',[E,I,G,F],3,up=True)
    if parapet:
        ang=math.atan2(dz,dx);count=max(1,int(length/3.9))
        for i in range(count):
            t=(i+.5)/count;cx=a[0]+dx*t-nx*(w/2-.27);cz=a[1]+dz*t-nz*(w/2-.27)
            g.box('basalt',cx,ha+(hb-ha)*t+h+.95,cz,1.35,.69,.52,ang,3.)

def wallcourse(points,label,inner=False,keep=False):
    parts=defaultdict(Geometry)
    for a,b in zip(points,points[1:]):
        length=math.dist(a,b);count=max(1,math.ceil(length/7.0))
        ps=np.linspace(a,b,count+1)
        for aa,bb in zip(ps,ps[1:]):
            x,z=(aa+bb)/2;sec='Balekilla' if keep else region(x,z)
            if inner and (sec!='Sanjeevani Machi' or x>-390):continue
            if any(math.hypot(x-gx,z-gz)<4.6 for _,gx,gz,*_ in gates):continue
            wall(parts[sec],aa,bb,2.5 if inner else 3.5,4 if inner else 5.5)
    for sec,g in parts.items():
        register(label,sec,'Fortification','Plan-derived','Patil et al., Fig. 8; OSM 1569578752' if keep else 'Patil et al., Fig. 8','Continuous coursed-basalt walls, wall walks and parapets. Alignment follows the mapped envelope; wall section and merlon rhythm are inferred.',g)

wallcourse(list(outline.exterior.coords),'Mountain-edge curtain wall')
inner=outline.buffer(-6.,join_style='round');inner=max(inner.geoms,key=lambda p:p.area) if inner.geom_type=='MultiPolygon' else inner
wallcourse(list(inner.exterior.coords),'Chilkhati inner wall',True)
wallcourse(list(citadel.exterior.coords),'Citadel enclosure',keep=True)

def bastion(name,x,z,sec,r,src,grade='Plan-derived'):
    g=Geometry();h=height(x,z);g.frustum('basalt',x,h-4,z,r*1.12,r,10.7,24,scale=3.)
    g.frustum('basalt',x,h+6.4,z,r+.23,r+.23,.45,24,scale=3.)
    for i in range(28):
        a,b=i*math.tau/28,(i+1)*math.tau/28;ca,sa=math.cos(a),math.sin(a);cb,sb=math.cos(b),math.sin(b);top=h+7.62
        ps=[(x+r*ca,h+6.85,z+r*sa),(x+r*ca,top,z+r*sa),(x+r*cb,top,z+r*sb),(x+r*cb,h+6.85,z+r*sb)]
        g.face('basalt',ps,3);ri=r-.6
        g.face('basalt',[(x+ri*ca,top,z+ri*sa),(x+ri*ca,h+6.85,z+ri*sa),(x+ri*cb,h+6.85,z+ri*sb),(x+ri*cb,top,z+ri*sb)],3)
        g.face('basalt',[ps[1],(x+ri*ca,top,z+ri*sa),(x+ri*cb,top,z+ri*sb),ps[2]],3,up=True)
        if i%2==0:g.box('basalt',x+(r-.3)*ca,top,z+(r-.3)*sa,1.2,.72,.64,a+math.pi/2,3)
    register(name,sec,'Bastion',grade,src,'Battered circular masonry drum with a recessed wall walk and crenellated parapet. Upper masonry is reconstructed.',g)

for name,px,pz,sec,r in [('North bastion',561,137,sections[0],5.2),('Padmavati east bastion',620,167,sections[0],5.6),('Pali gate bastion',492,294,sections[0],5.5),('Chilkhati bastion I',298,466,sections[1],6),('Chilkhati bastion II',272,499,sections[1],5.2),('Chilkhati bastion III',249,520,sections[1],5.6),('Ridge watch bastion',208,547,sections[1],5.2),('Lower bastion I',145,594,sections[1],5.2),('Lower bastion II',122,615,sections[1],4.7),('Sanjeevani terminal bastion',49,684,sections[1],6.8),('Kaleshwari bastion',706,704,sections[2],6.6),('Suvela chilkhati bastion',860,630,sections[2],6.1),('Eastern bastion',1043,663,sections[2],5.8)]:
    px,pz=survey_point(px,pz);bastion(name,px,pz,sec,r,'Patil et al., Figs. 8-9')
for i,(px,pz) in enumerate([(-25,-202),(-143,-31),(120,94)]):bastion(['Citadel north bastion','Citadel west bastion','Citadel east bastion'][i],px,pz,'Balekilla',6.1,'Patil et al., Fig. 9; OSM enclosure')

for label,x,z,ang,sec,osm_id in gates:
    h=height(x,z)+.1;g=Geometry();ca,sa=math.cos(ang),math.sin(ang)
    def P(u,v,w):return (x+u*ca-w*sa,h+v,z+u*sa+w*ca)
    for s in [-1,1]:
        cx,cy,cz=P(s*3.55,-2,0);g.box('basalt',cx,cy,cz,3.65,9,4.4,ang,2.5)
        cx,cy,cz=P(s*1.84,0,-.4);g.box('teak',cx,cy,cz,.28,3.5,2.9,ang)
    for i in range(18):
        a,b=i*math.pi/18,(i+1)*math.pi/18
        u,v=1.75*math.cos(a),3.35+1.75*math.sin(a);U,V=1.75*math.cos(b),3.35+1.75*math.sin(b)
        for dep in [-2.2,2.2]:g.face('basalt',[P(u,v,dep),P(u,7,dep),P(U,7,dep),P(U,V,dep)] if dep<0 else [P(U,V,dep),P(U,7,dep),P(u,7,dep),P(u,v,dep)],2.2)
        g.face('basalt',[P(u,v,-2.2),P(U,V,-2.2),P(U,V,2.2),P(u,v,2.2)],2.2)
    g.box('basalt',x,h+6.85,z,10.95,.45,4.95,ang)
    for i in range(6):
        px,py,pz=P(-4.9+i*1.96,7.3,-1.85);g.box('basalt',px,py,pz,1.14,.85,.65,ang)
    for i in range(10):
        px,py,pz=P(0,-.14*i,-2.6-i*.42);g.box('basalt',px,py-.45,pz,3.9,.45,.46,ang)
    register(label,sec,'Gateway','Mapped feature',f'OpenStreetMap node {osm_id}; Patil et al., Fig. 9','Mapped gateway, aligned to the reconstructed perimeter. Timber leaves, barrel arch and stair approach are architectural hypotheses.',g)

print('Building roofs, courtyards, water systems and residential fabric...',flush=True)
def housegeom(w,d,ht=3.1,temple=False,veranda=True):
    g=Geometry();g.box('basalt',0,0,0,w+.9,.7,d+.9,scale=2.7)
    g.box('lime',0,.68,0,w,ht,d,scale=4)
    for side in [-1,1]:g.box('teak',0,.7+ht-.23,side*d/2,w+.2,.26,.22)
    g.box('teak',0,.72,-d/2-.06,min(1.42,w*.2),2.24,.14)
    for j in [-1,1]:g.box('teak',j*.82,.7,-d/2-.07,.17,2.45,.20)
    g.box('teak',0,3.02,-d/2-.1,1.85,.22,.19)
    for off in [.95,1.85,2.54]:g.box('Iron_fittings',0,off,-d/2-.14,1.35,.065,.065)
    bays=max(2,round(w/4));
    for j in range(bays):
        u=-w/2+(j+.5)*w/bays
        if abs(u)>1.4:
            g.box('teak',u,1.8,-d/2-.07,1.05,1.12,.16)
            g.box('basalt',u,1.72,-d/2-.1,1.28,.12,.28)
        g.box('teak',u,1.65,d/2+.04,.91,1.1,.12)
        g.box('teak',u,.7,d/2+.07,.15,ht,.17)
    for side in [-1,1]:
        for at in [-.27,.27]:g.box('teak',side*(w/2+.045),1.7,d*at,.14,1.05,.88)
        for at in [-.49,.49]:g.box('teak',side*(w/2+.015),.69,d*at,.19,ht,.21)
    eave=ht+.7;W=w/2+.7;D=d/2+.65;ridge=max(.15,W-D*.68);rise=max(1.15,min(3.9,d*.34));L=(-ridge,eave+rise,0);R=(ridge,eave+rise,0)
    corners=[(-W,eave,-D),(W,eave,-D),(W,eave,D),(-W,eave,D)]
    for f in [[corners[0],L,R,corners[1]],[corners[1],R,corners[2]],[corners[2],R,L,corners[3]],[corners[3],L,corners[0]]]:g.face('clay_tile',f,2.2,up=True)
    g.box('clay_tile',0,eave+rise-.06,0,ridge*2+.25,.2,.26)
    for side in [-1,1]:g.box('teak',0,eave-.16,side*D,W*2,.2,.16)
    if veranda:
        depth=1.6;g.box('basalt',0,0,-d/2-depth/2,w+.5,.54,depth+.3)
        for j in range(bays+1):
            xx=-w/2+j*w/bays;g.box('teak',xx,.54,-d/2-depth,.22,eave-.86,.22);g.box('basalt',xx,.5,-d/2-depth,.4,.3,.4)
        g.box('teak',0,eave-.48,-d/2-depth,w+.6,.24,.23)
        g.face('clay_tile',[(-W,eave+.15,-d/2),(W,eave+.15,-d/2),(W,eave-.36,-D-depth),(-W,eave-.36,-D-depth)],2.2,up=True)
    if temple:
        radius=min(w,d)*.23
        for i in range(4):g.frustum('basalt',w*.26,eave+rise*.4+i*.65,0,radius*(1-i*.19),radius*(.78-i*.17),.85,8,math.pi/8)
        g.frustum('lime',w*.26,eave+rise*.4+2.7,0,radius*.3,.03,1.25,8)
    return g

def footrect(poly):
    r=list(poly.minimum_rotated_rectangle.exterior.coords);a,b,c=r[0:3];w,d=math.dist(a,b),math.dist(b,c);ang=math.atan2(b[1]-a[1],b[0]-a[0]);
    if d>w:w,d=d,w;ang+=math.pi/2
    return poly.centroid.x,poly.centroid.y,w,d,ang

modules={}
def building(name,sec,x,z,w,d,ang,grade,source,kind='Residence',temple=False,ht=3.1):
    ca,sa=math.cos(ang),math.sin(ang);corners=[(x+u*ca-v*sa,z+u*sa+v*ca) for u,v in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
    hh=heights(corners);y=float(hh.max())+.04;key=(round(w,2),round(d,2),ht,temple)
    if key not in modules:modules[key]=model.mesh(f'{kind}_module_{len(modules)+1:03d}',housegeom(w,d,ht,temple))
    node=register(name,sec,kind,grade,source,'Basalt plinth, lime-finished walling, timber joinery and a pitched clay-tile roof. Lost upper work is inferred; interior finishes are not reconstructed.',mesh=modules[key],translation=[x,y,z],rotation=[0,-math.sin(ang/2),0,math.cos(ang/2)])
    foundation=Geometry();deep=max(.35,y-float(hh.min())+.25);foundation.box('basalt',0,-deep,0,w+.85,deep,d+.85,scale=3.)
    model.node('Stepped_foundation',node,mesh=model.mesh('Plinth',foundation));occupied.append(Polygon(corners).buffer(4))

for key,(points,t) in ways.items():
    if key not in water_levels:continue
    poly=Polygon(points).buffer(0);x,z=poly.centroid.coords[0];g=Geometry();level=water_levels[key]+.22;sec=region(x,z)
    if citadel.contains(poly.centroid):sec='Balekilla'
    for tri in triangulate(poly):
        if poly.covers(tri.representative_point()):g.face('Reservoir_water',[(xx,level,zz) for xx,zz in list(tri.exterior.coords)[:3]],up=True)
    for a,b in zip(points,points[1:]):
        ln=math.dist(a,b)
        if ln<.08:continue
        xx,zz=(a[0]+b[0])/2,(a[1]+b[1])/2;ang=math.atan2(b[1]-a[1],b[0]-a[0]);y=min(height(xx,zz)-1.1,level-1.2)
        g.box('basalt',xx,y,zz,ln+.05,level-y+.36,1.15,ang,2.5)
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

def pennant(x,z,h,sec):
    g=Geometry();y=height(x,z);g.frustum('basalt',x,y-.2,z,1.2,.88,.9,8);g.frustum('teak',x,y+.6,z,.14,.085,h,8)
    for a in range(5):
        u=a/5;v=(a+1)/5;pts=[(x+u*3.8,y+h-.15-u*.35,z+math.sin(u*8)*.25),(x+v*3.8,y+h-.15-v*.35,z+math.sin(v*8)*.25),(x+v*3.8,y+h-1.9+v*1.4,z+math.sin(v*8)*.25),(x+u*3.8,y+h-1.9+u*1.4,z+math.sin(u*8)*.25)]
        g.face('Saffron_cloth',pts);g.face('Saffron_cloth',list(reversed(pts)))
    model.node('Ceremonial_pennant',groups[sec],mesh=model.mesh('Saffron_pennant',g))
pennant(-24,-85,11,'Balekilla');pennant(45,-543,8,'Padmavati Machi')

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
def canopy(g,cx,y,cz,r,h,mat):
    sides=7;angle=random.random()*6;lo=[];hi=[]
    for j in range(sides):
        a=j*math.tau/sides+angle;rr=r*random.uniform(.8,1.15);lo.append((cx+rr*math.cos(a),y+h*.25+random.uniform(-.2,.2),cz+rr*math.sin(a)));hi.append((cx+rr*.75*math.cos(a),y+h*.67,cz+rr*.75*math.sin(a)))
    for j in range(sides):
        k=(j+1)%sides;g.face(mat,[lo[j],hi[j],hi[k],lo[k]]);g.face(mat,[hi[k],hi[j],(cx,y+h,cz)],up=True);g.face(mat,[lo[j],lo[k],(cx,y,cz)])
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