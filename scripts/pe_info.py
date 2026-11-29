# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import pefile, sys, hashlib, math
pe = pefile.PE(sys.argv[1])
print("Timestamp:", pe.FILE_HEADER.TimeDateStamp)
import datetime; print(datetime.datetime.utcfromtimestamp(pe.FILE_HEADER.TimeDateStamp))
for s in pe.sections:
    print(s.Name.rstrip(b'\0'), hex(s.VirtualAddress), s.SizeOfRawData, round(s.get_entropy(),2))
print("Imphash", pe.get_imphash())
if hasattr(pe,'DIRECTORY_ENTRY_IMPORT'):
    for e in pe.DIRECTORY_ENTRY_IMPORT:
        print(e.dll.decode(), len(e.imports), [i.name.decode() if i.name else i.ordinal for i in e.imports][:40])
if hasattr(pe,'FileInfo'):
    for fi in pe.FileInfo:
        for x in fi:
            if hasattr(x,'StringTable'):
                for st in x.StringTable:
                    for k,v in st.entries.items(): print(k.decode(), v.decode())
sec = pe.OPTIONAL_HEADER.DATA_DIRECTORY[4]
print("Security dir", sec.VirtualAddress, sec.Size)
print("Overlay offset", pe.get_overlay_data_start_offset())
