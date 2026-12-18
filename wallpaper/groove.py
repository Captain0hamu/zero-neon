from scene import *
from scipy.interpolate import PchipInterpolator

def dark(c,mask):
    grey=cv.cvtColor(c,cv.COLOR_RGB2GRAY).astype(np.float32)
    yy=(grey-58)*.77+32+np.maximum(grey-135,0)*.38
    rim=(255-cv.GaussianBlur(mask,(0,0),8)).astype(np.float32)/148.
    return byte(yy[...,None]*[1,.94,1.025]+[2,2,12]+rim[...,None]*[32,12,43])
def cloth(c,mask):
    rim=(255-cv.GaussianBlur(mask,(0,0),9)).astype(np.float32)/148.
    return byte(c.astype(np.float32)*[1.08,1.,1.04]+[-13,-12,-5]+rim[...,None]*[30,10,36])
def flesh(c,m):
    return colorize(c,[.86,.79,.82],[6,-2,4])
def sneaks(c,m):
    return colorize(c,[1.1,1.07,1.09],[0,-8,7])
def skin(c,m):
    t=detail(c,.77,3.4).astype('float32')
    edge=(255-cv.GaussianBlur(m,(0,0),9)).astype(np.float32)/183.
    return byte(t*[1.135,1.07,1.12]+[5,-3,4]+edge[...,None]*[61,21,65])

def build():
    global chest,pelvis,upper,sleeve,fist,thigh,calf,foot,face,palms
    body=resize(load(ROOT/'black.jpg'),1400,1792)
    leg=resize(load(ROOT/'blue.jpg'),1400,1792)[292:1632,592:992].copy()
    j=body[170:980,350:950].copy()
    j[437:505,145:180]=np.minimum(j[437:505,145:180],40)
    handref=leg.copy()
    # Retouch the part of the pants occluded by the model's hand.
    for y in range(637,754):
        f=(y-636)/(754-636)
        leg[y,251:279]=mix(leg[636,251:279].astype('float32'),leg[754,251:279].astype('float32'),f)
    for y in range(655,703):
        leg[y,156:214]=leg[y-1,156:214]
    thigh=cut(leg,[(29,688),(39,648),(84,639),(172,639),(238,642),(261,654),
       (268,733),(262,809),(271,879),(278,945),(276,975),(267,1001),(239,1021),(198,1023),
       (159,1001),(115,953),(88,896),(56,821),(39,762)],(147,716),(201,956),feather=1.4,grade=dark)
    calf=cut(leg,[(119,929),(141,904),(190,882),(234,884),(261,903),(273,933),(282,1011),
       (278,1056),(287,1125),(287,1223),(277,1263),(258,1298),(232,1296),(191,1283),
       (179,1252),(163,1181),(146,1110),(130,1024)],(201,956),(223,1285),feather=1.4,grade=dark)
    pickup=body[1540:1740,744:1044]
    foot=cut(pickup,[(53,20),(130,20),(126,51),(158,68),(181,92),(202,110),
        (243,137),(251,153),(250,163),(216,170),(158,173),(102,165),(46,157),
        (36,148),(37,126),(47,103),(49,70),(53,52)],(90,45),feather=1.4,grade=sneaks)
    chest=cut(j,[(215,137),(240,114),(290,134),(321,83),(357,129),(412,132),
       (449,143),(475,176),(490,218),(498,317),(469,405),(464,446),(473,504),
       (462,574),(461,625),(413,662),(361,681),(299,691),(214,679),(157,650),(143,610),
       (130,561),(138,517),(167,471),(131,428),(122,353),(116,284),
       (120,221),(154,187)],(302,186),(306,633),feather=1.8,grade=cloth)
    pelvis=cut(j,[(157,600),(241,618),(374,606),(451,612),(504,687),(504,723),(419,778),
        (343,798),(252,792),(152,753),(142,688)],(317,678),feather=2.4,grade=cloth)
    upper=cut(leg,[(277,88),(298,86),(315,103),(335,149),(358,212),(375,281),
          (384,341),(390,389),(375,421),(352,434),(317,428),(295,406),(287,355),
          (272,268),(283,209),(271,160)],(300,143),(339,382),feather=1.4,grade=dark)
    leg[534:592,282:301]=leg[534:592,306:325]
    leg[544:583,301:306]=leg[544:583,306:311]
    sleeve=cut(leg,[(300,353),(320,335),(345,331),(370,340),(384,365),(388,406),(386,469),(382,511),
        (370,570),(347,656),(316,645),(276,631),(286,583),(291,536),(294,496),
        (301,427)],(339,382),(310,643),feather=1.4,grade=dark)
    fist=cut(handref,[(276,630),(311,635),(347,655),(346,679),(338,708),(320,721),(302,726),
       (283,734),(263,733),(259,729),(263,722),(278,703),(285,678),(285,667),(282,664),
       (277,681),(274,690),(265,701),(258,703),(255,700),(260,682),(266,661),(269,645)],
       (310,645),feather=1.1,grade=flesh)
    half=[(340,5),(295,9),(260,20),(223,42),(194,71),(171,110),(155,154),(132,197),
        (113,232),(100,298),(71,321),(75,358),(73,392),(84,430),(83,453),
        (101,468),(114,518),(139,570),(173,607),(209,629),(254,647),(301,658)]
    shape=half+[(340,660)]+[(680-x,y) for x,y in half[::-1][:-1]]
    face=cut(src1[:,300:980],shape,(340,278),feather=2.1,curved=True,grade=skin,trim=.74)
    palms=[]
    for side in (1,-1):
        p=[(275,155),(306,124),(338,98),(394,61),(452,28),(513,1),(606,0),(603,20),
           (566,41),(521,77),(498,111),(458,165),(436,209),(414,255),(404,304),
           (367,322),(321,322),(294,309),(257,325),(236,298),(231,257),(246,208)]
        palms.append(cut(src1 if side==1 else np.ascontiguousarray(src1[:,::-1]),p,(640,278),feather=2.3,grade=skin,trim=.74))
build()
def expressions():
    # Separate deformations at the eyelids, brows and jaw, with a stationary silhouette.
    h,w=face.im.shape[:2]
    y,x=np.indices((h,w),np.float32)
    u=(x-face.anchor[0])/face.unit
    v=(y-face.anchor[1])/face.unit
    eyes=np.exp(-((np.abs(u)-97)/63)**4)
    eyelid=eyes*np.exp(-(v/31)**2)*np.tanh(v/7)*20
    brows=eyes*np.exp(-((v+62)/36)**2)*11
    lip=np.exp(-(u/89)**2-((v-198)/88)**2)
    jaw=-lip*np.tanh((v-209)/37)*14
    glance=np.exp(-(v/13.5)**2)*eyes*15
    def draw(d,here,headmat,b):
        blink=bell(b,1.56,.099)+bell(b,13.84,.094)+bell(b,16.47,.09)+bell(b,19.45,.085)
        look=sin(b*pi)*.65+sin(b*3*pi)*.45*float(17<=b<19)
        bounce=((1-cos(2*b*pi))*.35+.80*bell(b,18.4,1.13))
        arch=cos(2*b*pi)*.55+bell(b,18,1.17)*.65
        offsety=(blink*eyelid+arch*brows+bounce*jaw)*face.unit
        im=cv.remap(face.im,x+glance*look,y+offsety,cv.INTER_LINEAR)
        Sprite(im,face.anchor,face.unit).draw(d,here,mat=headmat)
    return draw
drawface=expressions()

# Beat, pelvis x/y, spine lean, head roll, left and right ankle x/y/roll,
# upper and lower sleeve directions, relative head size.
floor=615
keys=[
 (0, 28,441,-14,-13, -103,615,0,113,615,0, 129,149,40,-47,1.02),
 (.45, 0,472,1,6, -103,615,0,84,596,15, 63,100,55,66,.97),
 (1, -28,441,14,13, -113,615,0,103,615,0, 40,-47,129,149,1.02),
 (1.46, 1,473,-2,-6, -84,596,-15,103,615,0, 55,66,63,100,.97),
 (2, 28,439,-14,-15, -103,615,0,113,615,0, 139,155,42,-48,1.05),
 (2.43, 0,471,0,5, -103,615,0,81,591,18, 66,112,55,69,.96),
 (3, -28,439,14,15, -113,615,0,103,615,0, 42,-48,139,155,1.05),
 (3.5, 0,475,0,-4, -83,615,0,83,615,0, 67,103,67,103,.94),
 (3.88, -23,438,-8,-12, -109,615,0,50,574,20, 81,159,54,145,1.02),
 (4.18,-57,431,-10,-11, -123,615,0,38,512,36, 65,159,7,66,1),
 (4.54,-83,474,6,11, -113,615,0,-28,608,5, 45,75,76,131,.97),
 (5,-105,443,15,18, -189,509,-38,-34,615,0, 6,53,72,166,1.02),
 (5.49,-55,474,-7,-9, -122,605,-7,12,615,0, 70,133,43,66,.99),
 (6,0,437,-13,-16, -68,615,0,110,502,38, 77,167,7,44,1.04),
 (6.5,53,469,5,9, -10,615,0,120,606,8, 44,90,69,135,.98),
 (7,96,441,9,13, 12,514,-37,159,615,0, 11,48,77,160,1.04),
 (7.49,57,465,-7,-10, -45,612,-6,149,615,0, 63,15,60,50,.99),
 (7.85,9,488,-1,4, -100,615,0,110,615,0, 49,-61,48,-71,1.04),
 (8,0,526,-2,-3, -95,615,0,95,615,0, 27,-98,35,-112,1.03),
 (8.46,38,492,-7,-14, -168,516,26,89,615,0, 24,-111,31,-108,1.1),
 (8.97,0,532,1,6, -91,615,0,91,615,0, 29,-105,30,-115,1.01),
 (9.46,-38,488,7,14, -89,615,0,168,511,-27, 28,-110,33,-111,1.1),
 (10,0,528,0,-3, -91,615,0,91,615,0, 29,-104,32,-116,1.02),
 (10.46,35,483,-7,-16, -177,504,31,89,615,0, 25,-108,33,-109,1.12),
 (11,0,533,0,4, -91,615,0,91,615,0, 27,-102,31,-117,1.02),
 (11.45,-34,484,7,16, -89,615,0,175,503,-31, 25,-110,33,-108,1.12),
 (11.9,0,526,0,-4, -96,615,0,96,615,0, 38,-86,41,-90,1.01),
 (12.15,0,539,0,-5, -104,615,0,104,615,0, 62,-10,62,-10,.98),
 (12.45,-12,420,-5,2, -126,568,-15,122,562,19, 99,85,99,85,1),
 (12.94,0,382,0,5, -156,517,-25,156,517,25, 125,132,125,132,1.02),
 (13.45,18,412,7,6,-131,561,-15,121,565,10, 111,96,113,95,.99),
 (13.79,8,521,0,-8, -111,615,0,104,615,0, 42,33,43,33,.96),
 (14,0,479,-3,-9, -111,615,0,104,615,0, 62,125,81,78,1.04),
 (14.52,34,456,-23,-28, -111,615,0,125,615,0, 145,254,116,113,1.01),
 (14.85,38,453,-21,-33, -111,615,0,125,615,0, 147,253,117,114,1.02),
 (15.36,0,496,2,9, -111,615,0,111,615,0, 80,131,80,131,.99),
 (15.88,-38,454,22,32, -125,615,0,111,615,0, 117,114,147,253,1.01),
 (16.19,-34,454,22,30, -125,615,0,111,615,0, 117,114,145,254,1.01),
 (16.64,0,484,0,0, -89,615,0,92,615,0, 85,138,85,138,.99),
 (17,0,453,0,-2, -89,615,0,92,615,0, 83,172,83,172,1.05),
 (17.5,-13,483,-5,-13, -89,615,0,92,615,0, 92,174,95,175,1.25),
 (18,19,456,4,13, -89,615,0,92,615,0, 90,177,90,174,1.28),
 (18.5,-16,479,-4,-13, -89,615,0,92,615,0, 96,176,91,171,1.34),
 (19,8,452,3,9, -89,615,0,92,615,0, 90,175,95,171,1.17),
 (19.4,0,486,-2,-1, -97,615,0,101,615,0, 82,157,86,130,.99),
 (19.7,14,455,-8,-8, -103,615,0,113,615,0, 116,148,68,22,1),
]
values=np.array(keys)
pose=PchipInterpolator(np.r_[values[-2:,0]-20,values[:,0],values[:2,0]+20],
                       np.vstack((values[-2:,1:],values[:,1:],values[:2,1:])))

def easy_step(track,b,period):
    # Ease the dancer's direction changes independently of the background clock.
    p=track(b)*.50+.25*(track((b-.14)%period)+track((b+.14)%period))
    jump=max(0,floor-max(p[5],p[8]))
    p[0]*=.60
    p[1]=451+.58*(p[1]-451)+.34*jump
    p[2:4]*=.60
    for j,side in [(4,-1),(7,1)]:
        p[j]=mix(side*82,p[j],.60)
        p[j+1]=floor-.49*(floor-p[j+1]-jump)-.07*jump
        p[j+2]*=.48
    for j in (10,12):
        p[j]=mix(14,p[j],.57)
        p[j+1]=mix(-8,p[j+1],.71)
    p[14]=mix(1,p[14],.52)
    return p

def chain(d,neck,rotat,b):
    # Two rows of tiny gold links, with swinging dollar medallion.
    n=36
    center=neck+rotat@xy(6*sin(pi*b-.72),69+4*sin(b*2*pi-.52))
    for e in (-1,1):
        p=neck+rotat@xy(e*40,-4)
        c=neck+rotat@xy(e*36+6*sin(pi*b),59)
        u=np.linspace(0,1,n)[:,None]
        bend=(1-u)**2*p+2*(1-u)*u*c+u**2*center
        points=pts(bend*S)
        cv.polylines(d,[points],False,(46,17,28,255),8,cv.LINE_AA)
        cv.polylines(d,[points],False,(212,122,42,255),5,cv.LINE_AA)
        for i,(x,y) in enumerate(points[::2]):
            cv.circle(d,(x,y),3,(242,164,64,255),-1,cv.LINE_AA)
            cv.circle(d,(x-1,y-1),1,(255,249,173,255),-1,cv.LINE_AA)
    c=pts((center+xy(0,11))*S)
    colors=[(47,24,39),(242,174,56),(255,234,144),(175,82,29),(228,127,26)]
    for r,col in zip([20,18,16,14,11],colors):cv.circle(d,c,r,(*col,255),-1,cv.LINE_AA)
    star=np.vstack([c+cvec((i*36-90)+14*sin(pi*b))*(13 if i%2==0 else 6) for i in range(10)])
    cv.fillPoly(d,[pts(star)],(255,248,173,255),cv.LINE_AA)
    return c/S
def two_bone(p,q,length,side):
    v=q-p
    n=max(1,hypot(*v))
    knee=xy(v[1],-v[0])*(side*math.sqrt(max(0,length**2-n*n*.25))/n)
    return (p+q)/2+knee
def groove(frame,b,stance=None,expression=None,panic=None):
    d=np.zeros((HH,WW,4),np.uint8)
    xx,yy,lean,tilt,lx,ly,lr,rx,ry,rr,la,lb,ra,rb,hs=easy_step(pose,b,20) if stance is None else stance
    center=xy(640+xx,yy)
    r=rot(lean)
    neck=center+r@xy(0,-142)
    hold=ramp(b,16.51,17.18)*ramp(b,19.52,18.86) if panic is None else panic
    vib=sin(2*b*pi)*hold
    tilt+=1.2*vib
    hsize=.352*hs
    here=neck+rot(tilt*.68)@xy(0,-83*hs-2*cos(2*pi*b))+xy(vib,0)
    headmat=rot(tilt)*xy(hsize,hsize*(.98+.012*cos(2*pi*b)))
    # A pelvis and two connected IK chains, keeping the supporting shoe planted.
    pelvis.draw(d,center,k=.355,ky=.316)
    legs=[]
    for e,x,y,a in [(-1,lx,ly,lr),(1,rx,ry,rr)]:
        hip=center+xy(e*33,1)
        ankle=xy(640+x,y)
        knee=two_bone(hip,ankle,94,e)
        legs.append((e,hip,knee,ankle,a))
        thigh.bone(d,hip,knee,.325,e)
    for e,hip,knee,ankle,a in legs:
        foot.draw(d,ankle,a,e*.36,.335)
        calf.bone(d,knee,ankle,.327,e)
    chest.bone(d,neck,center,.401)
    shine=chain(d,neck,r,b)
    arms=[]
    for e,a,a2 in [(-1,la,lb),(1,ra,rb)]:
        shoulder=neck+r@xy(63*e,5)
        elbow=shoulder+rot(-a*e)@xy(0,77)
        wrist=elbow+rot(-a2*e)@xy(0,71)
        if hold>0:
            wrist=mix(wrist,here+headmat@xy(e*358,-4),hold)
            elbow=mix(elbow,two_bone(shoulder,wrist,114,-e),hold)
        upper.bone(d,shoulder,elbow,.416,e)
        arms.append((e,elbow,wrist,a2))
    (expression or drawface)(d,here,headmat,b)
    shades=ramp(b,3.02,3.92)*ramp(b,12.56,11.64)
    if stance is None and shades>0:
        point=here+headmat@xy(0,-11)-xy(0,(1-shades)*94)
        angle=tilt-8.75+(1-shades)*12+3*bell(b,3.91,.14)
        shade.draw(d,point,a=angle,k=hsize*1.32,ky=hsize*1.83,opacity=ramp(shades,0,.68))
        glint=bell(b,4.07,.24)+bell(b,7.12,.18)+bell(b,10.6,.28)
        twinkle.draw(d,point+rot(tilt)@xy(54,-13),k=.88,opacity=glint,add=True)
    contact=ramp(hold,.60,.96)
    for e,elbow,wrist,a in arms:
        if contact<1:
            fist.draw(d,wrist,-mix(a,175,hold)*e,e*.482,.46,opacity=1-contact)
        sleeve.bone(d,elbow,wrist,.43,e)
    if contact>0:
        for palm,(e,_,wrist,_) in zip(palms,arms):
            m=headmat*xy(-e,1)*(.72+.28*contact)
            palm.draw(d,wrist-m@xy(-358,-4),mat=m,opacity=contact)
    # Ground contact and a distorted partial reflection.
    shadow=frame[int(574*S):]
    mat=np.zeros(shadow.shape[:2],np.uint8)
    weight=ramp(yy,385,438)
    cv.ellipse(mat,(round((640+xx*.68)*S),round(79*S)),(round(S*(128+45*weight)),19),0,0,360,round(40+74*weight),-1)
    for x,y in [(lx,ly),(rx,ry)]:
        cv.ellipse(mat,(round((640+x)*S),round(80*S)),(76,10),0,0,360,round(141*ramp(y,560,615)),-1)
    mat=cv.GaussianBlur(mat,(0,0),8)
    cv.multiply(shadow,cv.merge([255-mat]*3),shadow,1/255)
    pond=frame[round(654*S):]
    ref=d[round(654*S)-len(pond):round(654*S)][::-1]
    ref=cv.GaussianBlur(ref,(15,5),3)
    pondmat=np.linspace(.24,.016,len(pond),dtype=np.float32)
    over(pond,byte(ref*pondmat[:,None,None]))
    over(frame,d)
    twinkle.draw(frame,shine+xy(6,-8),18*b,k=.64,opacity=.66*(.5+.5*cos(pi*b))**6,add=True)
    return d

def frame(b,bg):
    out=bg.copy()
    skyshow(out,b)
    groove(out,b)
    crowd(out,b)
    return out
if __name__=='__main__':
    import sys
    bg=np.load('bg.npy')
    for b in map(float,sys.argv[1:] or [0]):
        shot=frame(b,bg)
        write('dance%g.jpg'%b,resize(shot,1280,720))
