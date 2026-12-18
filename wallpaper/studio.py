import math
from math import pi, sin, cos, hypot, atan2, radians, degrees, exp
import numpy as np
import cv2 as cv
from scipy.interpolate import splprep, splev
from pathlib import Path

cv.setNumThreads(1)
W,H=1280,720
S=1.5
WW,HH=round(W*S),round(H*S)
ROOT=Path(__file__).resolve().parent/'assets'
def load(p):
    a=cv.imread(str(p),cv.IMREAD_UNCHANGED)
    if a.shape[2]==4: return cv.cvtColor(a,cv.COLOR_BGRA2RGBA)
    return cv.cvtColor(a,cv.COLOR_BGR2RGB)

def write(p,a):
    params=[cv.IMWRITE_JPEG_QUALITY,97] if str(p).lower().endswith(('.jpeg','.jpg')) else []
    cv.imwrite(str(p),cv.cvtColor(a[:,:,:3],cv.COLOR_RGB2BGR),params)
def resize(a,w,h):
    return cv.resize(a,(int(w),int(h)),interpolation=cv.INTER_AREA if w<a.shape[1] else cv.INTER_CUBIC)
def byte(v):
    return np.clip(v,0,255).astype('uint8')
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def ramp(x,a,b):
    return smooth((x-a)/(b-a))
def bell(x,c,w):
    return exp(-((x-c)/w)**2)
def mix(a,b,t):
    return a+(b-a)*t
def xy(x,y):
    return np.array([x,y],np.float32)
def cvec(a):
    return xy(cos(radians(a)),sin(radians(a)))
def rot(a):
    x,y=cvec(a)
    return np.array([[x,-y],[y,x]],dtype=np.float32)
def pts(a):
    return np.rint(a).astype('int32')
def curve(p):
    q=np.array(p,np.float64)
    tck,u=splprep(np.vstack([q,q[:1]]).T,per=True,s=0,k=2)
    return np.array(splev(np.linspace(0,1,len(p)*12),tck)).T
def mattemask(shape,p,feather=1,curved=False):
    mat=np.zeros(shape[:2],np.uint8)
    if curved: p=curve(p)
    cv.fillPoly(mat,[pts(p)],255,cv.LINE_AA)
    if feather>0: mat=cv.GaussianBlur(mat,(0,0),feather)
    return mat
def premul(rgb,a):
    return cv.merge([cv.multiply(c,a,scale=1/255) for c in cv.split(rgb)]+[a])
def over(dst,src):
    # Pre-multiplied "over", for either an RGB background or a transparent stage.
    inv=cv.bitwise_not(cv.extractChannel(src,3))
    if dst.shape[2]==4:
        cv.multiply(dst,cv.merge([inv]*4),dst,1/255)
        cv.add(dst,src,dst)
    else:
        cv.multiply(dst,cv.merge([inv]*3),dst,1/255)
        cv.add(dst,cv.cvtColor(src,cv.COLOR_RGBA2RGB),dst)
def put(dst,src,x0,y0,opacity=1,add=False):
    h,w=dst.shape[:2];y1=min(h,y0+src.shape[0]);x1=min(w,x0+src.shape[1])
    xa,ya=max(0,x0),max(0,y0)
    if xa>=x1 or ya>=y1 or opacity<=0:return
    d=dst[ya:y1,xa:x1]
    s=src[ya-y0:y1-y0,xa-x0:x1-x0]
    if opacity!=1: s=cv.convertScaleAbs(s,alpha=opacity)
    if add:
        if s.shape[2]<d.shape[2]:s=cv.merge([*cv.split(s),np.zeros(s.shape[:2],np.uint8)])
        elif s.shape[2]>d.shape[2]: s=cv.cvtColor(s,cv.COLOR_RGBA2RGB)
        cv.add(d,s,d)
    else:over(d,s)
class Sprite:
    def __init__(self,rgba,anchor=(0,0),unit=1):
        self.im=rgba
        self.anchor=np.array(anchor,np.float32)
        self.unit=unit
        h,w=rgba.shape[:2]
        self.corners=np.array([[0,0],[0,h],[w,0],[w,h]],np.float32)-self.anchor
    def draw(self,dst,pos,a=0,k=1,ky=None,opacity=1,add=False,mat=None):
        if opacity<.003:return
        if mat is None: mat=rot(a)*xy(k,k if ky is None else ky)
        xform=mat*(S/self.unit)
        at=np.array(pos,np.float32)*S
        bounds=self.corners@xform.T+at
        x0,y0=np.floor(bounds.min(axis=0)-1).astype(int).clip(0)
        x1,y1=np.minimum(np.ceil(bounds.max(axis=0)+2).astype(int),dst.shape[1::-1])
        if x1<=x0 or y1<=y0:return
        shift=at-xform@self.anchor-[x0,y0]
        s=cv.warpAffine(self.im,np.column_stack((xform,shift)),(x1-x0,y1-y0),flags=cv.INTER_LINEAR)
        put(dst,s,x0,y0,opacity,add)
    def bone(self,dst,p,q,width=1,flip=1):
        v=q-p
        d=degrees(atan2(v[1],v[0]))
        m=rot(d)@np.diag([hypot(*v)/self.length,width*flip])@rot(-self.angle)
        self.draw(dst,p,mat=m)
def cut(image,path,origin,end=None,unit=1,feather=.9,curved=False,grade=None,trim=True):
    p=np.array(path,np.float32)*unit
    o=np.array(origin,np.float32)
    if curved:p=curve(p)
    m=6+4*feather*unit
    l,t=np.maximum(np.floor(p.min(axis=0)-m).astype(int),0)
    r,b=np.minimum(np.ceil(p.max(axis=0)+m).astype(int),image.shape[1::-1])
    c=image[t:b,l:r].copy()
    alpha=mattemask(c.shape,p-[l,t],feather*unit)
    if c.shape[2]==4:alpha=cv.min(alpha,c[:,:,3])
    c=c[:,:,:3]
    if grade is not None:c=grade(c,alpha)
    rgba=premul(c,alpha)
    step=unit
    anchor=o*unit-[l,t]
    if type(trim)==float and trim!=1:
        rgba=resize(rgba,round(rgba.shape[1]*trim),round(rgba.shape[0]*trim))
        anchor*=trim
        step*=trim
    sp=Sprite(rgba,anchor,step)
    if end is not None:
        v=end-o
        sp.angle=degrees(atan2(v[1],v[0]))
        sp.length=hypot(*v)
    return sp

def radiant(r,c,sharp=1.0):
    side=round(2*r*S)+1
    y,x=np.ogrid[-1:1:side*1j,-1:1:side*1j]
    u=np.minimum(1,np.sqrt(x*x+y*y))
    p=(np.exp(-u*u*sharp*4)-exp(-sharp*4)).clip(0,1)
    return Sprite(byte(p[:,:,None]*np.array(c)),((side-1)/2,)*2,S)
def star():
    n=181
    y,x=np.ogrid[-1:1:n*1j,-1:1:n*1j]
    dx=np.abs(x);dy=np.abs(y)
    r=dx**2+dy**2
    shine=np.exp(-r*9)*.25+np.exp(-r*70)*.48
    shine+=np.exp(-r*2.5)*1.6*(np.exp(-dx*(30+160*dy))+np.exp(-dy*(30+160*dx)))
    return Sprite(byte(shine[...,None]*[255,233,187]),(90,90),3)
twinkle=star()
src1=load(ROOT/'maxresdefault.png')
src2=load(ROOT/'3B73969D-FEF9-46DC-AF24-5B48494A2920.PNG')
src3=load(ROOT/'18CD1656-E46B-418A-A90C-21692E7683E9.PNG')
