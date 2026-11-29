# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import dnfile,sys,os,struct
pe=dnfile.dnPE(sys.argv[1]); out=sys.argv[2]
rva=pe.net.struct.ResourcesRva; base=pe.get_offset_from_rva(rva); data=pe.__data__
for r in pe.net.mdtables.ManifestResource:
    off=base+r.Offset; n=struct.unpack_from('<I',data,off)[0]; blob=data[off+4:off+4+n]
    name=str(r.Name); open(os.path.join(out,name.replace('/','_')),'wb').write(blob); print(n,name)
