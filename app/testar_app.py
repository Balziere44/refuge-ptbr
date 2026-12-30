"""Install, repair, update, remove and the failures, on a made-up game folder: python testar_app.py <teste.exe> <PRM.exe> <original achievement file> <scratch folder>"""
import functools, gzip, hashlib, http.server, os, shutil, subprocess, sys, threading
from pathlib import Path
exe, prm, ach, tmp = map(Path, sys.argv[1:5]); ROOT = Path(__file__).resolve().parents[1]; ok = True
sha = lambda b: hashlib.sha256(b).hexdigest()
game = tmp / 'Jogo com acentuação'; web = tmp / 'web'
for d in (game, web): shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
(game / 'System').mkdir(); shutil.copy(prm, game / 'PRM.exe'); shutil.copy(ach, game / 'System/achievement_list_EN.lub'); A = game / 'System/achievement_list_EN.lub'; orig = ach.read_bytes(); assert b'--PTBR' not in orig
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(web))); threading.Thread(target=srv.serve_forever, daemon=True).start()
app = subprocess.Popen([str(exe), '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding='utf-8')       # one process for all of it: twenty launches in a row look like malware to an antivirus
def run(cmd, folder=game, base=f'http://127.0.0.1:{srv.server_port}/', zipped=''):
    app.stdin.write(f'{cmd}\t{folder}\t{base}' + (f'\t{zipped}' if zipped else '') + '\n'); app.stdin.flush(); l = app.stdout.readline()
    if not l: sys.exit(f'the app died, exit code {app.wait()}')
    r, s = l.rstrip('\n').split('\t', 1); return int(r), s
def check(what, good, saw=''):
    global ok; ok &= bool(good); print('ok  ' if good else 'FAIL', what, '' if good else saw)
def publish(v, asi, txt, broken=False, app='1.0.0'):       # no program is ever published, only its sum
    d = web / v; d.mkdir(exist_ok=True); (d / 'textos.gz').write_bytes(gzip.compress(txt[:-9] if broken else txt)); (d / 'conquistas.gz').write_bytes(gzip.compress(cq))
    (web / 'versao.txt').write_text(f'versao={v}\napp={app}\nmodulo={sha(asi)}\ntextos={sha(txt)}\nconquistas={sha(cq)}\nconquistas_de={sha(orig)}\npontos={pontos}\nnotas=x\n', 'utf-8', newline='\n')
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'app/assinar.ps1'), str(web / 'versao.txt')], check=True)
V = next(l[7:] for l in (ROOT / 'dist/versao.txt').read_text('utf-8').splitlines() if l.startswith('versao=')); up = lambda n: '.'.join(V.split('.')[:2] + [str(int(V.split('.')[2]) + n)])
pontos = next(l[7:] for l in (ROOT / 'dist/versao.txt').read_text('utf-8').splitlines() if l.startswith('pontos='))
cq = orig + b'-- other\n--PTBR 12345678\n'
listing = lambda: sorted(str(p.relative_to(game)) for p in game.rglob('*') if p.is_file())
asi = (ROOT / 'modulo/ptbr.asi').read_bytes(); txt = (ROOT / 'saida/PTBR/textos.dat').read_bytes()
NONET = 'http://127.0.0.1:9/'; ON, OFF = game / 'ptbr.asi', game / 'PTBR/ptbr.asi'
def unzip(): shutil.copytree(ROOT / 'pacote/PTBR', game / 'PTBR', dirs_exist_ok=True)
r, s = run('ver'); check('empty folder reads as not installed', r == 0 and 'versao  inteira False' in s, s)
r, s = run('instalar', base=NONET); check('without the PTBR folder it says so', r == 2 and 'Falta a pasta PTBR' in s and A.read_bytes() == orig, (r, s))
unzip(); before = listing()
r, s = run('instalar', base=NONET); check('installs without internet', r == 0 and f'versao {V} inteira True compativel True' in s and ON.exists() and not OFF.exists(), (r, s))
t = A.read_bytes(); check('achievements translated on disk', t != orig and b'\n--PTBR ' in t[-20:] and (game / 'PTBR/achievement_list_EN.lub').read_bytes() == orig)
r, s = run('remover'); check('turns off', r == 0 and listing() == before and A.read_bytes() == orig and 'versao  inteira' in s, (s, listing()))
run('instalar', base=NONET); ON.unlink(); r, s = run('instalar', base=NONET); check('missing module is noticed', r == 2, (r, s))
unzip(); r, s = run('instalar', base=NONET); check('extracting again repairs', 'inteira True' in s and A.read_bytes() == t, s)
new = txt + bytes(x ^ 0xA5 for x in b'Zz test\0Zz teste\0'); publish(up(1), asi, new, broken=True)
r, s = run('instalar'); check('a broken download changes nothing', r == 2 and (game / 'PTBR/textos.dat').read_bytes() == txt, (r, s))
publish(up(1), asi, new); good = (web / 'versao.txt').read_bytes(); (web / 'versao.txt').write_bytes(good.replace(up(1).encode(), up(2).encode()))
r, s = run('instalar'); check('a manifest with a bad signature is ignored', f'versao {V} inteira True' in s and (game / 'PTBR/textos.dat').read_bytes() == txt, s); (web / 'versao.txt').write_bytes(good)
r, s = run('instalar'); check('updates from the web', f'versao {up(1)} inteira True' in s and (game / 'PTBR/textos.dat').read_bytes() == new, s); check('achievements follow the update', A.read_bytes() == cq and (game / 'PTBR/achievement_list_EN.lub').read_bytes() == orig)
(game / 'PTBR/textos.dat').write_bytes(new[:9000]); r, s = run('instalar'); check('a file cut in half is downloaded again', f'versao {up(1)} inteira True' in s and (game / 'PTBR/textos.dat').read_bytes() == new, (r, s))
publish(up(2), asi + b'x', txt); r, s = run('instalar'); check('a version with another module waits for the zip', f'versao {up(1)} inteira True' in s and ON.read_bytes() == asi, s)
publish(up(3), asi, txt, app='99.0.0'); r, s = run('instalar'); check('a version for a newer app waits for the zip', f'versao {up(1)} inteira True' in s, s)
ON.write_bytes(asi[:-1] + b'x'); r, s = run('ver'); check('a swapped module is noticed', 'inteira False' in s, s); r, s = run('instalar', base=NONET); check('and refused', r == 2, (r, s))
unzip(); run('instalar', base=NONET); r, s = run('remover'); check('removes', r == 0 and listing() == before and A.read_bytes() == orig, (s, listing()))
run('instalar', base=NONET); patched = orig + b'\n-- patched\n'; A.write_bytes(patched); run('remover'); check('keeps a file a game patch brought', A.read_bytes() == patched and listing() == before, listing()); A.write_bytes(orig)
b = bytearray(prm.read_bytes()); i = b.find(bytes.fromhex('558bec83ec188d45fc56578d793c506a')); b[i + 3] ^= 1; (game / 'PRM.exe').write_bytes(b); r, s = run('instalar', base=NONET); check('another PRM.exe reads as not compatible', 'compativel False' in s, s); run('remover')
r, s = run('instalar', folder=web); check('wrong folder says so', r == 2 and 'Não achei o jogo' in s, s)
os.chmod(A, 0o444); r, s = run('instalar', base=NONET); check('read-only achievements', r == 0 and b'--PTBR' in A.read_bytes()[-20:], (r, s)); os.chmod(A, 0o666); run('remover')
stub = game / 'PRM.exe'; shutil.copy(r'C:\Windows\SysWOW64\PING.EXE', stub); p = subprocess.Popen([str(stub), '-n', '30', '127.0.0.1'], stdout=subprocess.DEVNULL); r, s = run('instalar'); p.kill(); p.wait(); check('game open is refused', r == 2 and 'aberto' in s, (r, s))
# the zip extracted somewhere else, such as Downloads: the app copies the folder PTBR to the game
shutil.copy(prm, game / 'PRM.exe'); shutil.rmtree(game / 'PTBR'); ON.unlink(missing_ok=True); A.write_bytes(orig); away = tmp / 'Transferências'; shutil.rmtree(away, ignore_errors=True); shutil.copytree(ROOT / 'pacote/PTBR', away / 'PTBR'); zipped = {p.name: p.read_bytes() for p in (away / 'PTBR').iterdir()}
r, s = run('instalar', base=NONET, zipped=away); check('zip extracted elsewhere: copies and installs', r == 0 and f'versao {V} inteira True' in s and ON.read_bytes() == asi and A.read_bytes() == t and {p.name: p.read_bytes() for p in (away / 'PTBR').iterdir()} == zipped, (r, s))
r, s = run('remover'); check('and turns off', r == 0 and A.read_bytes() == orig and not ON.exists() and OFF.exists(), (r, s)); run('instalar', base=NONET, zipped=away); ON.write_bytes(asi[:-1] + b'x')
r, s = run('instalar', base=NONET, zipped=away); check('and repairs a broken install', r == 0 and 'inteira True' in s and ON.read_bytes() == asi, (r, s))
m = game / 'PTBR/versao.txt'; old = asi + b'old'; ON.write_bytes(old); m.write_text(m.read_text('utf-8').replace(f'versao={V}', 'versao=0.9.0').replace(sha(asi), sha(old)), 'utf-8', newline='\n')
r, s = run('instalar', base=NONET, zipped=away); check('and brings a new module over an old version', r == 0 and f'versao {V} inteira True' in s and ON.read_bytes() == asi, (r, s))
run('remover'); shutil.rmtree(game / 'PTBR'); (away / 'PTBR/textos.dat').write_bytes(txt[:5000]); r, s = run('instalar', base=NONET, zipped=away); check('a broken zip is refused and nothing is copied', r == 2 and not (game / 'PTBR').exists(), (r, s))
# a version with another module: the app brings the zip of Releases, puts it beside itself and installs
import io, zipfile
def pack(v, asi, signed=True):
    b = io.BytesIO(); m = (web / 'versao.txt').read_bytes()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z: [z.writestr(n, x) for n, x in {'Refuge PT-BR.exe': b'new app', 'LEIA-ME PT-BR.txt': b'x', 'PTBR/capa.png': b'x', 'PTBR/conquistas.dat': cq, 'PTBR/ptbr.asi': asi, 'PTBR/textos.dat': txt, 'PTBR/versao.txt': m}.items()]
    d = web / f'v{v}'; d.mkdir(exist_ok=True); (d / 'Refuge-PT-BR.zip').write_bytes(b.getvalue()); p = web / 'programa.txt'; p.write_text(f'programa={v}\nzip={sha(b.getvalue())}\n', 'utf-8', newline='\n')
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'app/assinar.ps1'), str(p)], check=True)
shutil.rmtree(away); shutil.copytree(ROOT / 'pacote/PTBR', away / 'PTBR'); E = away / 'Refuge PT-BR.exe'; E.write_bytes(b'old app'); run('instalar', base=NONET, zipped=away); asi2 = asi + b'2'; same = lambda: E.read_bytes() == b'old app' and (away / 'PTBR/ptbr.asi').read_bytes() == asi and ON.read_bytes() == asi and not Path(str(E) + '.antigo').exists()
(web / 'programa.txt').unlink(missing_ok=True); publish(up(4), asi2, txt); r, s = run('trocar', zipped=away); check('no package published yet: nothing changes', r == 0 and 'trocado' not in s and same(), (r, s))
pack(up(4), asi2); z = web / f'v{up(4)}/Refuge-PT-BR.zip'; good = z.read_bytes(); z.write_bytes(good + b'x'); r, s = run('trocar', zipped=away); check('a package with another sum is refused', r == 2 and 'não é o original' in s and same(), (r, s)); z.write_bytes(good)
p = web / 'programa.txt'; g = p.read_bytes(); p.write_bytes(g.replace(b'zip=', b'zip=0')[:-2] + b'\n'); r, s = run('trocar', zipped=away); check('a package with a bad signature is ignored', r == 0 and 'trocado' not in s and same(), (r, s)); p.write_bytes(g)
r, s = run('trocar', zipped=away); check('the app changes itself', r == 0 and 'trocado' in s and E.read_bytes() == b'new app' and (away / 'PTBR/ptbr.asi').read_bytes() == asi2 and ON.read_bytes() == asi, (r, s))
r, s = run('instalar', base=NONET, zipped=away); check('and the new one installs the new module', r == 0 and f'versao {up(4)} inteira True' in s and ON.read_bytes() == asi2 and A.read_bytes() == cq, (r, s))
print('ALL OK' if ok else 'FAILED'); app.stdin.close(); srv.shutdown()
