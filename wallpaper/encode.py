from render import *
from scipy.spatial import cKDTree
import ctypes as c
from PIL import Image

def dither(pal):
    pal=np.array(Image.open(pal).convert('RGBA')).reshape(256,4)
    cols=np.ascontiguousarray(pal[:255,:3])
    bgra=pal[:,[2,1,0,3]].tobytes()
    levels=np.arange(1.5,256,4)
    box=np.stack(np.meshgrid(levels,levels,levels,indexing='ij'),-1).reshape((-1,3))
    weights=[1,1.115,.975]
    lut=np.ascontiguousarray(cKDTree(cols*weights).query(box*weights,k=8,workers=4)[1],np.uint8)
    rand=np.random.default_rng(151).standard_normal((256,256),dtype='float32')
    noise=rand-cv.GaussianBlur(rand,(5,5),.76)
    noise=noise.ravel().argsort().argsort().reshape(rand.shape).astype(np.float32)/rand.size
    noise=np.ascontiguousarray(np.tile(noise,(5,8))[:HH,:WW],np.float32)
    last=np.zeros((HH,WW,3),np.uint8)
    out=np.zeros((HH,WW),np.uint8)
    pack=c.CDLL('./dither.so').pack
    pack.argtypes=[c.c_int]+[c.c_void_p]*6+[c.c_int]
    pack.restype=None
    def frame(pic,first):
        pack(WW*HH,pic.ctypes.data,last.ctypes.data,out.ctypes.data,lut.ctypes.data,cols.ctypes.data,noise.ctypes.data,first)
        return out.data,bgra
    return frame
def save(n,name):
    convert=dither('palette.png')
    cmd=['./ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','pal8',
        '-s',f'{WW}x{HH}','-framerate',str(fps),'-i','-','-loop','0','-gifflags','+offsetting+transdiff',name]
    with sp.Popen(cmd,stdin=sp.PIPE) as p, ThreadPoolExecutor(3) as pool:
        for idx,pic in enumerate(pool.map(gen,range(n),buffersize=5)):
            a,b=convert(pic,idx==0)
            p.stdin.write(a)
            p.stdin.write(b)
        p.stdin.close()
        assert p.wait()==0
    print(name,Path(name).stat().st_size)
if __name__=='__main__':
    t=perf_counter()
    if 'sample' in sys.argv:
        save(10,'blue.gif')
        Image.open('blue.gif').convert('RGB').save('blue.png')
    else:save(N,'CosmicGroove.gif')
    print('seconds:',perf_counter()-t)
