"""Draw the REDLINE three-stroke emblem into a multi-resolution Windows icon."""
from pathlib import Path
from struct import pack
import sys,zlib

def logo(n):
    def coverage(x,y):
        u=abs(x-.5)-.294
        v=abs(y-.5)-.294
        if max(0,u)**2+max(0,v)**2>.171**2:
            return (0,0,0,0)
        if .299<=y<=.701:
            tx=x+.42*(y-.5)
            if any(abs(tx-c)<.068 for c in (.328,.5,.672)):
                return (255,250,239,255)
        return (int(248-58*y),int(25-20*y),int(31-18*y),255)
    raw=bytearray()
    factor=4 if n<=64 else 2
    for y in range(n):
        raw.append(0)
        for x in range(n):
            samples=[coverage((x+(i+.5)/factor)/n,(y+(j+.5)/factor)/n) for i in range(factor) for j in range(factor)]
            active=sum(a for r,g,b,a in samples)//255
            for c in range(3):
                raw.append(round(sum(p[c] for p in samples)/max(active,1)))
            raw.append(round(255*active/len(samples)))
    def chunk(tag,d):
        return pack('>I',len(d))+tag+d+pack('>I',zlib.crc32(tag+d))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack('>2I5B',n,n,8,6,0,0,0))+
            chunk(b'IDAT',zlib.compress(bytes(raw),9))+chunk(b'IEND',b''))

if __name__=='__main__':
    sizes=[16,20,24,32,40,48,64,128,256]
    header=pack('<HHH',0,1,len(sizes))
    data=b''
    for n in sizes:
        bitmap=logo(n)
        header+=pack('<BBBBHHII',n%256,n%256,0,0,1,32,len(bitmap),6+16*len(sizes)+len(data))
        data+=bitmap
    Path(sys.argv[1]).write_bytes(header+data)
