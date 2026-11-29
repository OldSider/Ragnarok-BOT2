# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import pefile,sys,subprocess
for p in sys.argv[1:]:
    pe=pefile.PE(p,fast_load=True); d=pe.OPTIONAL_HEADER.DATA_DIRECTORY[4]
    if not d.Size: print(p,"sem assinatura"); continue
    raw=open(p,'rb').read()[d.VirtualAddress+8:d.VirtualAddress+d.Size]
    import tempfile; t=tempfile.NamedTemporaryFile(suffix='.der',delete=False); t.write(raw); t.close()
    out=subprocess.run(['openssl','pkcs7','-inform','DER','-in',t.name,'-print_certs','-noout'],capture_output=True,text=True).stdout
    print("==",p); print("\n".join(l for l in out.splitlines() if l.startswith('subject')))
