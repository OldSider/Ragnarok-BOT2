# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import dnfile, sys
pe = dnfile.dnPE(sys.argv[1]); md = pe.net.mdtables
print("== TYPES ==")
for t in md.TypeDef:
    ns=str(t.TypeNamespace); 
    if ns.startswith('KoreLauncher') or ns=='' :
        ms=[str(m.row.Name) for m in t.MethodList] if t.MethodList else []
        print(f"{ns}.{t.TypeName}: {ms}")
print("== MEMBERREFS (external API used) ==")
seen=set()
for r in md.MemberRef:
    try: cls=r.Class.row; n=f"{getattr(cls,'TypeNamespace','')}.{getattr(cls,'TypeName','')}::{r.Name}"
    except Exception: n=str(r.Name)
    seen.add(n)
for n in sorted(seen): print(n)
