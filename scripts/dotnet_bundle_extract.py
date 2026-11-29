# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import sys, struct, os, zlib
data = open(sys.argv[1],'rb').read()
out = sys.argv[2]
sig = bytes.fromhex("8b1202b96a612038727b930214d7a03213f5b9e6efae3318ee3b2dce24b36aae")
i = data.find(sig); hdr = struct.unpack_from('<q', data, i-8)[0]
p = hdr
def rd(fmt):
    global p; v = struct.unpack_from(fmt, data, p); p += struct.calcsize(fmt); return v[0]
def rs():
    global p; n=0; sh=0
    while True:
        b=data[p]; p+=1; n|=(b&0x7f)<<sh; sh+=7
        if b<0x80: break
    s=data[p:p+n].decode(); p+=n; return s
major=rd('<I'); minor=rd('<I'); cnt=rd('<i'); bid=rs()
print("bundle v",major,minor,"files",cnt,"id",bid)
if major>=2: p+=8*4+8
for _ in range(cnt):
    off=rd('<q'); size=rd('<q'); csz=rd('<q') if major>=6 else 0; t=data[p]; p+=1; path=rs()
    blob=data[off:off+(csz or size)]
    if csz: blob=zlib.decompress(blob,-15)
    dst=os.path.join(out,path.replace('\\','/')); os.makedirs(os.path.dirname(dst) or out,exist_ok=True)
    open(dst,'wb').write(blob); print(t,size,csz,path)
