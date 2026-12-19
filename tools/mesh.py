"""Small indexed, UV-mapped glTF 2.0 writer. Geometry is measured in metres."""
import json, math, struct
from collections import defaultdict
import numpy as np

class Geometry:
    def __init__(self):
        self.parts = defaultdict(lambda: [[],[],[],[]])
        self.colors = {}

    def face(self, material, points, scale=2.0, uv=None, up=False):
        a, b, c = [np.asarray(v, dtype=float) for v in points[:3]]
        n = np.cross(b-a,c-a); length = np.linalg.norm(n)
        if length < 1e-7: return
        n /= length
        if up and n[1] < 0:
            points = list(reversed(points)); n = -n
            if uv is not None: uv = list(reversed(uv))
        p,norm,t,idx = self.parts[material]; start=len(p)
        axis = np.argmax(np.abs(n))
        if uv is None:
            uv = [((v[2] if axis==0 else v[0])/scale,(v[2] if axis==1 else -v[1])/scale) for v in points]
        p.extend(points); norm.extend([n.tolist()]*len(points)); t.extend(uv)
        for j in range(1,len(points)-1): idx.extend([start,start+j,start+j+1])

    def box(self, mat, x, y, z, w, h, d, angle=0, scale=2.0):
        c,s = math.cos(angle),math.sin(angle)
        corners=[(x+a*c-b*s, y+v, z+a*s+b*c) for a,v,b in [(-w/2,0,-d/2),(w/2,0,-d/2),(w/2,0,d/2),(-w/2,0,d/2),(-w/2,h,-d/2),(w/2,h,-d/2),(w/2,h,d/2),(-w/2,h,d/2)]]
        for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:self.face(mat,[corners[i] for i in f],scale)

    def frustum(self, mat, x, y, z, rb, rt, h, sides=16, angle=0, scale=2.0):
        ring=lambda r,v:[(x+r*math.cos(i*2*math.pi/sides+angle),v,z+r*math.sin(i*2*math.pi/sides+angle)) for i in range(sides)]
        lo,hi=ring(rb,y),ring(rt,y+h)
        for i in range(sides):
            j=(i+1)%sides; width=2*math.pi*(rb+rt)/2/sides/scale
            self.face(mat,[lo[i],hi[i],hi[j],lo[j]],uv=[(i*width,h/scale),(i*width,0),((i+1)*width,0),((i+1)*width,h/scale)])
        if rt>.001:self.face(mat,list(reversed(hi)),scale)
        self.face(mat,lo,scale)

class Model:
    def __init__(self, scene='Rajgad Fort | c. 1674 CE', root='Rajgad_Fort_1674',
                 origin=(73.6825, 18.2455, 700),
                 generator='Fort Atlas | Rajgad reconstruction pipeline 1.0',
                 copyright='Geographic features: OpenStreetMap contributors, ODbL. Terrain: Mapzen / USGS SRTM.'):
        self.bin=bytearray();self.mat={}
        self.doc={'asset':{'version':'2.0','generator':generator,'copyright':copyright},'scene':0,'scenes':[{'name':scene,'nodes':[0]}],'nodes':[],'meshes':[],'materials':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'accessors':[],'bufferViews':[]}
        self.node(root,extras={'units':'metres','upAxis':'Y','north':'-Z','originWGS84':list(origin),'status':'Evidence-graded interpretive environment, not a measured 1674 survey.'})
    def node(self,name,parent=None,**kwargs):
        i=len(self.doc['nodes']);self.doc['nodes'].append({'name':name,**kwargs})
        if parent is not None:self.doc['nodes'][parent].setdefault('children',[]).append(i)
        return i
    def view(self,raw,target=None):
        self.bin.extend(b'\0'*((-len(self.bin))%4));offset=len(self.bin);self.bin.extend(raw)
        v={'buffer':0,'byteOffset':offset,'byteLength':len(raw)}
        if target:v['target']=target
        i=len(self.doc['bufferViews']);self.doc['bufferViews'].append(v);return i
    def accessor(self,ar,kind,component,bounds=False):
        dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[component];a=np.asarray(ar,dtype=dtype)
        v=self.view(a.tobytes(),34963 if kind=='SCALAR' else 34962)
        d={'bufferView':v,'componentType':component,'count':len(a),'type':kind}
        if bounds:d.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        i=len(self.doc['accessors']);self.doc['accessors'].append(d);return i
    def image(self,path):
        j=len(self.doc['images']);self.doc['images'].append({'name':path.stem,'bufferView':self.view(path.read_bytes()),'mimeType':'image/jpeg' if path.suffix=='.jpg' else 'image/png'})
        i=len(self.doc['textures']);self.doc['textures'].append({'source':j,'sampler':0});return {'index':i}
    def material(self,name,color,roughness=.9,image=None,normal=None,orm=None,metal=0):
        p={'baseColorFactor':[*color,1],'metallicFactor':metal,'roughnessFactor':roughness}
        m={'name':name,'pbrMetallicRoughness':p,'doubleSided':False}
        if image:p['baseColorTexture']=self.image(image)
        if normal:m['normalTexture']={**self.image(normal),'scale':.55}
        if orm:
            p['metallicRoughnessTexture']=self.image(orm)
            m['occlusionTexture']={**p['metallicRoughnessTexture'],'strength':.6}
        self.mat[name]=len(self.doc['materials']);self.doc['materials'].append(m)
    def mesh(self,name,geom):
        prim=[]
        for material,(p,n,uv,ix) in geom.parts.items():
            if not len(ix):continue
            mt=self.doc['materials'][self.mat[material]]
            textured='baseColorTexture' in mt['pbrMetallicRoughness']
            # Weld only identical positions, normals and UVs. Preserve hard masonry edges.
            fields=[p,n,uv] if textured else [p,n]
            if material in geom.colors:fields.append(geom.colors[material])
            packed=np.column_stack(fields).astype('<f4')
            packed,remap=np.unique(packed,axis=0,return_inverse=True)
            idx=remap[np.asarray(ix,dtype=int)].ravel();p,n=packed[:,:3],packed[:,3:6]
            attributes={'POSITION':self.accessor(p,'VEC3',5126,True),'NORMAL':self.accessor(n,'VEC3',5126)}
            if textured:
                uv=packed[:,6:8];attributes['TEXCOORD_0']=self.accessor(uv,'VEC2',5126)
            if material in geom.colors:attributes['COLOR_0']=self.accessor(packed[:,-3:],'VEC3',5126)
            if 'normalTexture' in mt:
                tri=idx.reshape(-1,3);dp1=p[tri[:,1]]-p[tri[:,0]];dp2=p[tri[:,2]]-p[tri[:,0]];du1=uv[tri[:,1]]-uv[tri[:,0]];du2=uv[tri[:,2]]-uv[tri[:,0]]
                det=du1[:,0]*du2[:,1]-du1[:,1]*du2[:,0];inv=np.divide(1.,det,out=np.zeros_like(det),where=np.abs(det)>1e-10)
                tang=(dp1*du2[:,1,None]-dp2*du1[:,1,None])*inv[:,None];bit=(dp2*du1[:,0,None]-dp1*du2[:,0,None])*inv[:,None]
                ta=np.zeros_like(p);ba=np.zeros_like(p)
                for k in range(3):np.add.at(ta,tri[:,k],tang);np.add.at(ba,tri[:,k],bit)
                ta-=n*np.sum(n*ta,axis=1,keepdims=True);ln=np.linalg.norm(ta,axis=1);bad=ln<1e-6
                if bad.any():
                    fallback=np.zeros_like(n[bad]);fallback[:,0]=1;fallback[np.abs(n[bad,0])>.85]=[0,0,1];ta[bad]=np.cross(n[bad],fallback)
                ta/=np.maximum(np.linalg.norm(ta,axis=1,keepdims=True),1e-9);sign=np.where(np.sum(np.cross(n,ta)*ba,axis=1)<0,-1,1)
                attributes['TANGENT']=self.accessor(np.column_stack([ta,sign]),'VEC4',5126)
            prim.append({'attributes':attributes,'indices':self.accessor(idx,'SCALAR',5123 if len(p)<65536 else 5125),'material':self.mat[material]})
        j=len(self.doc['meshes']); self.doc['meshes'].append({'name':name,'primitives':prim});return j
    def write(self,path):
        self.doc['buffers']=[{'byteLength':len(self.bin)}]
        j=json.dumps(self.doc,ensure_ascii=True,separators=(',',':')).encode();j+=b' '*((-len(j))%4);self.bin.extend(b'\0'*((-len(self.bin))%4))
        path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(self.bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin)