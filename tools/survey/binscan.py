import sys,re,struct
# binscan.py DISC [skipext...]  -> per-file SJIS density for ISO9660 on .bin (2352) or .iso
path=sys.argv[1]; skip=tuple(x.upper() for x in sys.argv[2:]) or ('.STR','.XA','.DA','.PSS','.BD','.VB','.VAB')
f=open(path,'rb'); raw=path.lower().endswith('.bin')
def sec(n,c=1):
    if not raw: f.seek(n*2048); return f.read(2048*c)
    out=bytearray()
    f.seek(n*2352); b=f.read(2352*c)
    for i in range(c): out+=b[i*2352+24:i*2352+2072]
    return bytes(out)
pat=re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\x20-\x7e\x0a\x0d]){8,}')
jp=re.compile(rb'[\x82\x83][\x40-\xfc]')
p=sec(16)
st=[(struct.unpack('<I',p[158:162])[0],struct.unpack('<I',p[166:170])[0],'')]
tot=0
while st:
    l,s,pre=st.pop(); d=sec(l,(s+2047)//2048); i=0
    while i<len(d):
        n=d[i]
        if n==0: i=(i//2048+1)*2048; continue
        r=d[i:i+n]; nm=r[33:33+r[32]]; e=struct.unpack('<I',r[2:6])[0]; sz=struct.unpack('<I',r[10:14])[0]; i+=n
        if nm in (b'\0',b'\1'): continue
        name=pre+'/'+nm.decode('latin1').split(';')[0]
        if r[25]&2: st.append((e,sz,name)); continue
        if name.upper().endswith(skip) or sz>60<<20: continue
        b=sec(e,(sz+2047)//2048)[:sz]; k=0; runs=0; samp=[]
        for m in pat.finditer(b):
            c=len(jp.findall(m.group()))
            if c>=4:
                runs+=1; k+=c
                if len(samp)<3 and c>=8: samp.append(m.group()[:50].decode('cp932','replace').replace('\n',' '))
        if k>=40: tot+=k; print('%-34s %10d runs=%6d kana=%7d  %s'%(name,sz,runs,k,' | '.join(samp)))
print('TOTAL kana-ish',tot)
