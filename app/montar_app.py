"""Pack a version: python montar_app.py 1.0.0 "what is new" -> dist/ (the texts the app downloads), pacote/ = Refuge-PT-BR.zip (what the player extracts).
No program goes in dist/: a version with another ptbr.asi makes the app ask the player for the new zip.
teste.exe, the same app with a command line, goes to the folder given in TESTE."""
import gzip, hashlib, os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
from compilar import cs
APP = Path(__file__).resolve().parent; ROOT = APP.parent
ver = sys.argv[1]; notas = sys.argv[2] if len(sys.argv) > 2 else ''
dist = ROOT / 'dist' / ver; dist.mkdir(parents=True, exist_ok=True)
asi = (ROOT / 'modulo/ptbr.asi').read_bytes(); txt = (ROOT / 'saida/PTBR/textos.dat').read_bytes(); sha = lambda b: hashlib.sha256(b).hexdigest()
(dist / 'textos.gz').write_bytes(gzip.compress(txt, 9, mtime=0))
jogo = Path(r'E:\Refuge\PTBR\achievement_list_EN.lub'); jogo = jogo if jogo.exists() else Path(r'E:\Refuge\System\achievement_list_EN.lub'); orig = jogo.read_bytes(); assert b'\n--PTBR ' not in orig[-20:]
with tempfile.TemporaryDirectory() as t:
    t = Path(t); (t / 'System').mkdir(); (t / 'PTBR').mkdir(); f = t / 'System/achievement_list_EN.lub'; f.write_bytes(orig)
    subprocess.run([str(ROOT / 'modulo/teste.exe'), 'conquistas', str(t) + '\\'], check=True, cwd=ROOT / 'modulo'); conq = f.read_bytes(); assert b'\n--PTBR ' in conq[-20:]
(dist / 'conquistas.gz').write_bytes(gzip.compress(conq, 9, mtime=0))
pontos = ','.join(f"{int(a, 16):x}:" + ''.join('..' if x == '0xcc' else x[2:] for x in re.findall(r'0x\w\w', b)) for a, b in re.findall(r'static const Spot \w+\s*= \{(0x\w+), \{([^}]+)\}', (ROOT / 'modulo/ptbr.c').read_text('utf-8'))); assert pontos.count(':') == 4
app = re.search(r'AssemblyVersion\("([\d.]+)"\)', (APP / 'Janela.cs').read_text('utf-8'))[1]
man = f'versao={ver}\napp={app}\nmodulo={sha(asi)}\ntextos={sha(txt)}\nconquistas={sha(conq)}\nconquistas_de={sha(orig)}\npontos={pontos}\nnotas={notas}\n'
(ROOT / 'dist/versao.txt').write_text(man, 'utf-8', newline='\n')
subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(APP / 'assinar.ps1'), str(ROOT / 'dist/versao.txt')], check=True)
pac = ROOT / 'pacote'; (pac / 'PTBR').mkdir(parents=True, exist_ok=True); [(pac / 'PTBR' / n).write_bytes(b) for n, b in (('ptbr.asi', asi), ('textos.dat', txt), ('conquistas.dat', conq), ('versao.txt', man.encode()), ('capa.png', (APP / 'capa.png').read_bytes()))]; exe = pac / 'Refuge PT-BR.exe'; cs(exe)
if os.environ.get('TESTE'): cs(Path(os.environ['TESTE']) / 'teste.exe', '/define:TESTE')
z = ROOT / 'Refuge-PT-BR.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as f: f.write(exe, exe.name); f.write(APP / 'LEIA-ME.txt', 'LEIA-ME PT-BR.txt'); [f.write(x, 'PTBR/' + x.name) for x in sorted((pac / 'PTBR').iterdir())]
print(exe.stat().st_size, z.stat().st_size, sha(exe.read_bytes()))
r = ROOT / 'README.md'; t = r.read_text('utf-8'); a, b = '<!-- somas -->\n', '<!-- /somas -->'
r.write_text(t[:t.index(a) + len(a)] + f'| Arquivo da {ver} | SHA-256 |\n|---|---|\n' + ''.join(f'| `{n}` | `{sha(x.read_bytes())}` |\n' for n, x in (('Refuge-PT-BR.zip', z), ('Refuge PT-BR.exe', exe), ('PTBR/ptbr.asi', pac / 'PTBR/ptbr.asi'))) + t[t.index(b):], 'utf-8', newline='\n')
