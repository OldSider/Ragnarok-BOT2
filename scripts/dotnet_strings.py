# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import dnfile,sys
pe=dnfile.dnPE(sys.argv[1]); us=pe.net.user_strings; d=us.__data__
i=1;out=[]
while i<len(d):
    n=d[i]; h=1
    if n&0x80==0: pass
    elif n&0xC0==0x80: n=((n&0x3f)<<8)|d[i+1]; h=2
    else: n=((n&0x1f)<<24)|(d[i+1]<<16)|(d[i+2]<<8)|d[i+3]; h=4
    s=d[i+h:i+h+n-1].decode('utf-16le','replace') if n else ''
    if s: out.append(s)
    i+=h+n
for s in out: print(repr(s)[1:-1][:300])
