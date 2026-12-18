from groove import *
from render import bg,Image,ThreadPoolExecutor,sp
from encode import dither
import sys

def track(steps):
    table=np.array(steps)
    return PchipInterpolator(np.r_[table[-2:,0]-8,table[:,0],table[:2,0]+8],
        np.vstack((table[-2:,1:],table[:,1:],table[:2,1:])))

run=track([
    (0,0,429,-13,-11, -96,615,0,113,492,28, 79,162,5,42,1.08),
    (.5,42,473,2,7, -12,615,0,100,615,0, 46,84,68,112,1.01),
    (1,91,431,9,18, 7,481,-42,136,615,0, 16,51,78,175,1.09),
    (1.5,79,475,-7,-9, -26,610,0,147,615,0, 65,117,43,61,1.02),
    (2,42,443,-16,-19, -64,615,0,155,532,14, 107,160,42,-21,1.13),
    (2.5,0,483,-1,7, -94,615,0,104,615,0, 53,77,59,112,1.04),
    (3,0,443,14,21, -190,517,25,71,615,0, 37,-19,116,160,1.14),
    (3.5,-10,465,0,0, -99,615,0,86,615,0, 86,123,69,86,1),
    (4,-34,430,-7,-13, -100,615,0,99,489,32, 74,174,7,51,1.08),
    (4.5,-87,474,8,12, -120,615,0,-29,604,5, 40,69,76,130,1.03),
    (5,-114,437,14,22, -200,487,-31,-45,615,0, 17,56,68,169,1.13),
    (5.5,-56,468,-7,-9, -122,606,-7,16,615,0, 67,135,43,78,1.01),
    (6,2,451,-16,-18, -87,615,0,190,528,-27, 122,148,39,-18,1.12),
    (6.5,5,497,0,4, -118,615,0,121,615,0, 65,49,61,71,1.04),
    (7,5,422,6,13, -150,552,-15,140,552,16, 127,145,121,147,1.15),
    (7.5,-3,482,0,-2, -102,615,0,91,615,0, 60,115,70,112,1.02)
])
panic=track([
    (0,0,486,-7,-13, -114,615,0,114,615,0, 96,170,96,170,1.32),
    (.5,-28,433,-4,8, -147,615,0,107,556,24, 91,170,91,170,1.24),
    (1,10,490,9,24, -119,615,0,117,615,0, 96,170,96,170,1.36),
    (1.5,33,435,6,-8, -110,555,-31,152,615,0, 96,170,96,170,1.26),
    (2,1,485,-8,-21, -122,615,0,110,615,0, 91,170,91,170,1.39),
    (2.5,-29,436,-8,10, -144,615,0,98,562,18, 99,170,99,170,1.24),
    (3,-12,505,3,18, -112,615,0,112,615,0, 81,133,81,133,1.2),
    (3.5,-20,435,-18,-22, -103,615,0,134,615,0, 137,156,71,11,1.12),
    (4,0,526,0,-5, -114,615,0,114,615,0, 58,18,60,18,1.15),
    (4.45,15,419,-4,5, -135,568,-15,131,565,25, 96,79,97,85,1.05),
    (5,0,393,0,6, -161,518,-24,158,518,24, 129,132,125,132,1.13),
    (5.55,-18,415,7,9,-128,560,-15,119,566,10, 111,93,112,97,1.07),
    (6,0,528,0,-6, -104,615,0,108,615,0, 47,9,45,11,1.11),
    (6.5,11,432,16,21, -143,615,0,119,615,0, 74,12,135,155,1.1),
    (7,19,481,0,9, -114,615,0,114,615,0, 81,142,83,142,1.24),
    (7.5,0,448,6,19, -132,615,0,135,615,0, 98,170,98,170,1.22),
])

def droplet():
    a=np.zeros((92,60,4),np.uint8)
    points=curve([(31,5),(46,39),(54,62),(47,80),(30,87),(13,81),(5,63),(12,43)])
    cv.fillPoly(a,[pts(points)],(19,50,101,255),cv.LINE_AA)
    cv.fillPoly(a,[pts((points-[30,62])*.88+[30,62])],(49,198,255,255),cv.LINE_AA)
    cv.ellipse(a,(32,65),(14,16),14,0,360,(143,242,255,255),-1,cv.LINE_AA)
    cv.ellipse(a,(41,57),(5,10),-16,0,360,(255,255,255,255),-1,cv.LINE_AA)
    return Sprite(a,(30,64))
drop=droplet()
eyeAura=radiant(69,[255,9,0],2.4)
eyeHot=radiant(32,[255,95,38],2.5)
ray=radiant(150,[255,65,48],1.7)

def expression(hot):
    # Inverse warp based on the original pixels: raised brows, wider eyelids,
    # clenched or open mouth with the original upper teeth.
    height,width=face.im.shape[:2]
    y,x=np.indices((height,width),np.float32)
    u=(x-face.anchor[0])/face.unit
    v=(y-face.anchor[1])/face.unit
    e=np.abs(u)-98
    eyes=np.exp(-(e/74)**4)
    brow=np.exp(-((v+77)/28)**2)*np.clip(e/51,-1,1)
    cheek=np.exp(-((np.abs(u)-145)/65)**2-((v-91)/54)**2)
    mouth=np.exp(-(u/122)**4)
    belt=np.exp(-((v-219)/77)**4)
    def draw(d,here,mat,b):
        amp=(1+cos(2*pi*b+.42))*.5
        tilt=1.0-(.58*bell(b,1.6,.14)+.47*bell(b,5.2,.14))
        eyemap=np.interp(v,[-300,-143,-93,-30,0,23,78,390],[-300,-143,-64,-12,0,10,78,390])
        dy=(eyemap-v)*eyes*(1.12 if hot else .94)*tilt-.8*eyes*brow*(-17 if hot else 12)
        dx=-(np.sign(u)*e*.23)*eyes*np.exp(-(v/31)**4)
        dx+=eyes*np.exp(-(v/19)**2)*12*sin(pi*b*2)
        if hot:
            gap=65+amp*44
            bottom=211+gap
            newv=np.interp(v,[-300,102,151,186,209,bottom,bottom+38,371,390],[-300,102,145,174,195,198,240,371,390])
            dy+=mouth*(newv-v)
            dx-=u*belt*mouth*.36
        else:
            dy+=mouth*belt*(-.33*(v-184)-21*(np.abs(u)/110)**1.8 + 5*sin(b*pi*2))
            dx-=u*belt*mouth*.43
        photo=cv.remap(face.im,(x+dx*face.unit).astype('float32'),(y+dy*face.unit).astype('float32'),cv.INTER_CUBIC)
        rgb=photo[:,:,:3].astype(np.float32)
        if hot:
            # Taper the two corners so the lower lip follows the jaw.
            radius=np.sqrt((u/77)**2+((v-(210+gap*.5))/(gap*.51))**2)
            opening=ramp(radius,1,.91)
            tongue=ramp(v,bottom-20+(u/13)**2,bottom-10+(u/13)**2)
            inner=np.array([39,6,26])+np.clip((v-215)/gap,0,1)[...,None]*[17,2,4]
            inner+=tongue[...,None]*[117,40,54]
            rgb=mix(rgb,inner,opening[...,None])
            rgb+=cheek[...,None]*[63,-22,-11]
        else:
            rgb+=cheek[...,None]*[22,-7,5]
        photo[:,:,:3]=byte(rgb)
        Sprite(photo,face.anchor,face.unit).draw(d,here,mat=mat)
        if hot:
            for side in (-1,1):
                pos=here+mat@xy(100*side,0)
                eyeAura.draw(d,pos,k=1.25,opacity=.9,add=True)
                eyeHot.draw(d,pos,k=.98,ky=.69,opacity=.97,add=True)
                ray.draw(d,pos,a=degrees(atan2(mat[1,0],mat[0,0])),k=.83,ky=.036,opacity=.73+.21*amp,add=True)
                twinkle.draw(d,pos,a=b*45,k=.65+.28*amp,opacity=.89,add=True)
        else:
            for side,delta in [(-1,.5),(1,0)]:
                f=(b*.75+delta)%1
                q=here+mat@xy(side*(193+22*f),-111+f*190)
                drop.draw(d,q,mat=mat*(.82+f*.23),opacity=ramp(f,0,.1)*ramp(f,1,.77))
                t=(b+delta)%1
                q=here+mat@xy(side*(258+115*t),-59-115*t+77*t*t)
                drop.draw(d,q,mat=mat@rot(57*side)*.63,opacity=sin(pi*t)**.7)
    return draw
faces={1:expression(False),2:expression(True)}
def pressure(b,level):
    frame=bg.copy()
    skyshow(frame,b,period=8,drive=level)
    if level==1:
        stance=easy_step(run,b,8)
        grip=0
    else:
        stance=easy_step(panic,b,8)
        grip=1-ramp(b,2.38,3.15)*ramp(b,7.54,6.80)
    groove(frame,b,stance=stance,expression=faces[level],panic=grip)
    crowd(frame,b,period=8)
    return frame

def export(level,label):
    with ThreadPoolExecutor(3) as pool:
        shots=list(pool.map(lambda i:pressure(i/10,level), range(0,80,7)))
    samples=np.vstack([resize(a,448,252) for a in shots])
    portraits=np.vstack([resize(a[74:650,668:1244],224,224) for a in shots])
    data=np.vstack([samples,np.hstack((portraits[::2],portraits[1::2]))])
    pal=Image.fromarray(data).quantize(colors=255,method=Image.Quantize.LIBIMAGEQUANT)
    palette=np.zeros((256,4),np.uint8)
    palette[:255,:3]=np.uint8(pal.getpalette()).reshape(-1,3)[:255]
    palette[:255,3]=255
    palette[255]=[0,255,0,0]
    Image.fromarray(palette.reshape((16,16,4))).save(label+'.png')
    convert=dither(label+'.png')
    name='CosmicGroove-'+label+'.gif'
    cmd=['./ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','pal8',
        '-s',f'{WW}x{HH}','-framerate','20','-i','-','-loop','0','-gifflags','+offsetting+transdiff',name]
    with sp.Popen(cmd,stdin=sp.PIPE) as p, ThreadPoolExecutor(3) as pool:
        for idx,pic in enumerate(pool.map(lambda i:pressure(i/10,level),range(80),buffersize=5)):
            a,c=convert(pic,idx==0)
            p.stdin.write(a)
            p.stdin.write(c)
        p.stdin.close()
        assert p.wait()==0
    print(name,Path(name).stat().st_size)
if __name__=='__main__':
    if 'render' in sys.argv:
        export(1,'Rush')
        export(2,'Overdrive')
    else:
        write('rush.jpg',resize(pressure(.1,1),1280,720))
        write('panic.jpg',resize(pressure(0,2),1280,720))
        write('pressure.jpg',np.vstack([np.hstack([resize(pressure(b,l)[:,420:1500],212,212)
                for b in t+np.arange(8)*.5]) for l in (1,2) for t in (0,4)]))
