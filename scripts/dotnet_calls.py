# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import dnfile,sys,struct
pe=dnfile.dnPE(sys.argv[1]); md=pe.net.mdtables; data=pe.__data__
def mname(tok):
    t=tok>>24; i=(tok&0xffffff)-1
    try:
        if t==0x0A:
            r=md.MemberRef[i]; c=r.Class.row; return f"{getattr(c,'TypeName','?')}::{r.Name}"
        if t==0x06:
            r=md.MethodDef[i]; return f"(own)::{r.Name}"
        if t==0x2B: return "generic"
    except Exception: return None
owner={}
for td in md.TypeDef:
    for m in (td.MethodList or []): owner[m.row_index]=str(td.TypeName)
want=sys.argv[2:]
for idx,m in enumerate(md.MethodDef,1):
    o=owner.get(idx,'')
    if not any(w in o for w in want): continue
    if not m.Rva: continue
    off=pe.get_offset_from_rva(m.Rva); h=data[off]
    if h&3==2: size=h>>2; code=data[off+1:off+1+size]
    else: size=struct.unpack_from('<I',data,off+4)[0]; code=data[off+12:off+12+size]
    calls=set()
    for j in range(len(code)-4):
        if code[j] in (0x28,0x6F,0x73):
            tok=struct.unpack_from('<I',code,j+1)[0]
            if tok>>24 in (0x0A,0x06):
                n=mname(tok)
                if n: calls.add(n)
    interesting=[c for c in calls if any(k in c for k in ('Rsa','RSA','Verify','Http','Get','Sha','Zip','Process','File::','Swap','Extract','Download','Parse','Apply','Copy','Delete'))]
    print(f"{o}.{m.Name}: {sorted(interesting)}")
