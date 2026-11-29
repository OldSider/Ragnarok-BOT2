# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import zipfile,sys,os
z=zipfile.ZipFile(sys.argv[1]); out=os.path.realpath(sys.argv[2])
for i in z.infolist():
    n=i.filename.replace('\\','/')
    dst=os.path.realpath(os.path.join(out,n))
    if not dst.startswith(out+os.sep): print("SKIP",n); continue
    if n.endswith('/'): os.makedirs(dst,exist_ok=True); continue
    os.makedirs(os.path.dirname(dst),exist_ok=True)
    with z.open(i) as s, open(dst,'wb') as d: d.write(s.read())
    os.chmod(dst,0o644)
