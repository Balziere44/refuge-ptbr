"""Pack a version: python montar_app.py 1.0.0 "what is new" -> dist/ (the texts the app downloads), pacote/ = Refuge-PT-BR.zip (what the player extracts).
dist/ has only texts: for a version with another ptbr.asi or app, the app brings the zip of Releases (publicar.py signs its sum).
teste.exe, the same app with a command line, goes to the folder given in TESTE."""
import gzip, hashlib, os, re, subprocess, sys, tempfile
from pathlib import Path
from compilar import cs
from empacotar import zipar
from original import conquistas
APP = Path(__file__).resolve().parent; ROOT = APP.parent
ver = sys.argv[1]; notas = sys.argv[2] if len(sys.argv) > 2 else ''
dist = ROOT / 'dist' / ver; dist.mkdir(parents=True, exist_ok=True)
asi = (ROOT / 'modulo/ptbr.asi').read_bytes(); txt = (ROOT / 'saida/PTBR/textos.dat').read_bytes(); sha = lambda b: hashlib.sha256(b).hexdigest()
(dist / 'textos.gz').write_bytes(gzip.compress(txt, 9, mtime=0))
orig = conquistas(r'E:\Refuge').read_bytes()
with tempfile.TemporaryDirectory() as t:
    t = Path(t); (t / 'System').mkdir(); (t / 'PTBR').mkdir(); f = t / 'System/achievement_list_EN.lub'; f.write_bytes(orig)
    subprocess.run([str(ROOT / 'modulo/teste.exe'), 'conquistas', str(t) + '\\'], check=True, cwd=ROOT / 'modulo'); conq = f.read_bytes(); assert b'\n--PTBR ' in conq[-20:]
(dist / 'conquistas.gz').write_bytes(gzip.compress(conq, 9, mtime=0))
pontos = ','.join(f"{int(a, 16):x}:" + ''.join('..' if x == '0xcc' else x[2:] for x in re.findall(r'0x\w\w', b)) for a, b in re.findall(r'static const Spot \w+\s*= \{(0x\w+), \{([^}]+)\}', (ROOT / 'modulo/ptbr.c').read_text('utf-8'))); assert pontos.count(':') == 4
app = '1.0.5.0'                                                             # the oldest app that can install this version; an older one asks the player for the new zip
prog = re.search(r'AssemblyVersion\("([\d.]+)"\)', (APP / 'Janela.cs').read_text('utf-8'))[1]
man = f'versao={ver}\napp={app}\nprograma={prog}\nmodulo={sha(asi)}\ntextos={sha(txt)}\nconquistas={sha(conq)}\nconquistas_de={sha(orig)}\npontos={pontos}\nnotas={notas}\n'
(ROOT / 'dist/versao.txt').write_text(man, 'utf-8', newline='\n')
subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(APP / 'assinar.ps1'), str(ROOT / 'dist/versao.txt')], check=True)
pac = ROOT / 'pacote'; (pac / 'PTBR').mkdir(parents=True, exist_ok=True); [(pac / 'PTBR' / n).write_bytes(b) for n, b in (('ptbr.asi', asi), ('textos.dat', txt), ('conquistas.dat', conq), ('versao.txt', man.encode()), ('capa.png', (APP / 'capa.png').read_bytes()))]; exe = pac / 'Refuge PT-BR.exe'; cs(exe)
if os.environ.get('TESTE'): cs(Path(os.environ['TESTE']) / 'teste.exe', '/define:TESTE')
z = ROOT / 'Refuge-PT-BR.zip'
zipar(exe, pac / 'PTBR/ptbr.asi', z)
print(exe.stat().st_size, z.stat().st_size, sha(exe.read_bytes()))
