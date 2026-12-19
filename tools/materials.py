"""Deterministic, tileable material studies, all authored for this environment."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

def generate_materials(out_dir):
    """Author the five base PBR material sets (basalt, clay tile, teak, lime, outcrop) into ``out_dir``."""
    TEXTURES=out_dir;TEXTURES.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(1674);random.seed(1674);size=512
    y,x=np.mgrid[0:size,0:size]
    noise=rng.normal(0,1,(size,size));grain=noise*4+gaussian_filter(noise,3,mode='wrap')*40
    def save(name,col,height,rough=.9):
        col=np.clip(col,0,255).astype('uint8');Image.fromarray(col).save(TEXTURES/f'{name}_basecolor.jpg',quality=91)
        h=gaussian_filter(height.astype(float),.8,mode='wrap');dx=(np.roll(h,1,1)-np.roll(h,-1,1))*.035;dy=(np.roll(h,1,0)-np.roll(h,-1,0))*.035
        normal=np.stack([dx,-dy,np.ones_like(dx)],-1);normal/=np.linalg.norm(normal,axis=2,keepdims=True);Image.fromarray(((normal*.5+.5)*255).astype('uint8')).save(TEXTURES/f'{name}_normal.png',optimize=True)
        orm=np.zeros_like(col);orm[:,:,0]=np.clip(238+h*.06,0,255);orm[:,:,1]=np.clip(rough*255+grain,60,255);Image.fromarray(orm).save(TEXTURES/f'{name}_orm.jpg',quality=88)
    masonry=Image.new('RGB',(size,size),(114,111,98));relief=Image.new('L',(size,size),25);draw=ImageDraw.Draw(masonry);rh=ImageDraw.Draw(relief)
    for row in range(16):
        start=random.randint(-75,-5);top=row*32
        while start<size:
            width=random.randint(38,91);r=random.randint(-20,20)
            pts=[(start+2,top+3),(start+width-5,top+2),(start+width-2,top+7),(start+width-3,top+28),(start+width-9,top+31),(start+4,top+29)]
            for off in [-512,0,512]:
                poly=[(u+off,v) for u,v in pts];draw.polygon(poly,fill=(101+r,99+r,89+r));rh.polygon(poly,fill=random.randint(155,180))
            start+=width
    save('basalt',np.asarray(masonry)+grain[:,:,None],np.asarray(relief)+grain,.94)
    tx=x/16;ty=y/32;ridge=(np.cos(tx*2*math.pi)*.5+.5)**2;seam=(ty%1)<.055
    clay=10*ridge+grain+15*(ty%1)-seam*30+np.sin(np.floor(tx)*7.2)*6
    save('clay_tile',np.array([148,76,44])+clay[:,:,None],ridge*90+(ty%1)*22-seam*25,.86)
    wave=np.sin(x*.56+3*np.sin(y*.012)+np.sin(x*.12))*5+np.sin(x*.19+np.sin(y*.026))*9+grain*.55
    save('teak',np.array([99,67,39])+wave[:,:,None],wave,.83)
    plaster=grain*.55+gaussian_filter(noise,13,mode='wrap')*150
    save('lime',np.array([200,178,137])+plaster[:,:,None],plaster,.98)
    stone=grain*1.7+15*np.sin(y*.24+np.sin(x*.025)*1.5)+np.sin(y*.65+x*.007)*8
    save('outcrop',np.array([99,94,78])+stone[:,:,None],stone*.8,.96)
    return ['basalt','clay_tile','teak','lime','outcrop']

def register_materials(model, out_dir):
    """Author the base PBR sets and register every shared material on ``model``."""
    for key in generate_materials(out_dir):
        model.material(key,[1,1,1],1,out_dir/f'{key}_basecolor.jpg',out_dir/f'{key}_normal.png',out_dir/f'{key}_orm.jpg')
    model.material('Reservoir_water',[.043,.145,.12],.24,metal=.1)
    model.material('Walkway_earth',[.37,.268,.14],.99)
    model.material('Saffron_cloth',[.86,.24,.034],1)
    model.material('Iron_fittings',[.07,.065,.05],.64,metal=.65)
    model.material('Leaf_olive',[.165,.202,.074],1)
    model.material('Leaf_acacia',[.105,.155,.057],1)
    model.material('Leaf_sunlit',[.225,.234,.085],1)
