# Analise estatica - KoreLauncher. Nao executa o arquivo analisado.
# Requer: pip install pefile dnfile
import pefile,sys,re,math
SUS=re.compile(rb'(https?://[\x21-\x7e]{4,}|[a-z0-9.-]+\.(?:com|net|org|br|io|app|xyz|ru|cn|top)\b|discord|telegram|webhook|Login Data|Cookies|Local State|leveldb|wallet|\.ssh|AppData|Chrome|Firefox|Opera|Brave|Steam|password|passwd|token|keylog|GetAsyncKeyState|SetWindowsHookEx|InternetOpen|WinHttp|URLDownload|socket|WSAStartup|connect|send|CreateRemoteThread|WriteProcessMemory|VirtualAllocEx|RegSetValue|CurrentVersion\\\\Run|schtasks|powershell|cmd\.exe|CryptUnprotectData|ShellExecute|CreateProcess)',re.I)
for p in sys.argv[1:]:
    pe=pefile.PE(p,fast_load=False); d=open(p,'rb').read()
    print(f"\n######## {p}  machine={hex(pe.FILE_HEADER.Machine)} ts={pe.FILE_HEADER.TimeDateStamp}")
    print(" sections:",[(s.Name.rstrip(b'\0').decode('latin1'),round(s.get_entropy(),2)) for s in pe.sections])
    sig=pe.OPTIONAL_HEADER.DATA_DIRECTORY[4]; print(" assinado:", bool(sig.Size))
    imps={}
    for e in getattr(pe,'DIRECTORY_ENTRY_IMPORT',[]):
        imps[e.dll.decode()]=[i.name.decode() if i.name else str(i.ordinal) for i in e.imports]
    for k,v in imps.items(): print(f"  {k} ({len(v)}): {', '.join(v[:60])}")
    if hasattr(pe,'DIRECTORY_ENTRY_EXPORT'):
        ex=[s.name.decode() if s.name else str(s.ordinal) for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]; print(f"  EXPORTS ({len(ex)}): {', '.join(ex[:40])}")
    strs=set(re.findall(rb'[\x20-\x7e]{6,}',d))|set(x.replace(b'\0',b'') for x in re.findall(rb'(?:[\x20-\x7e]\x00){6,}',d))
    hits=sorted(s for s in strs if SUS.search(s))
    print("  strings suspeitas:",len(hits))
    for s in hits[:60]: print("    ",s[:150].decode('latin1'))
