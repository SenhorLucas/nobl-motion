import numpy as np
from scipy.special import erfc
R=np.load('/home/claude/tex/rows.npz')
def row(n): return R[n]/257.0   # 8-bit-equivalent float
def srgb_encode(Y): return np.where(Y <= 0.0031308, 12.92*Y, 1.055*np.power(Y,1/2.4)-0.055)
def lstar_to_code(L):
    L=np.asarray(L,float); Y=np.where(L>8,((L+16)/116)**3,L*27/24389)
    return np.round(srgb_encode(Y)*65535)/257.0
def lin(v): v=np.asarray(v)/255; return np.where(v<=0.04045,v/12.92,((v+0.055)/1.055)**2.4)
def Lstar(v):
    Y=lin(v); return np.where(Y>216/24389,116*np.cbrt(Y)-16,Y*24389/27)
def orig_A(W):
    s=np.round(np.linspace(0,255,10))*257/257.0; return np.repeat(s,W//10)
def usm_fit(y, edges, sigmas, mask, W):
    x=np.arange(W)+0.5; best=None
    for s in sigmas:
        cols=[]
        for e in edges:
            d=x-e; k=erfc(np.abs(d)/(s*np.sqrt(2))); cols+=[np.where(d>0,k,0),np.where(d<0,k,0)]
        X=np.array(cols).T[mask]; c,*_=np.linalg.lstsq(X,y[mask],rcond=None); r=X@c-y[mask]
        rms=np.sqrt(np.mean(r**2))
        if best is None or rms<best[0]: best=(rms,s,c,np.abs(r).max())
    return best
