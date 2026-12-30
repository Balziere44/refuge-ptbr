"""The app changes itself for a newer one, with the real window, on a made-up game folder and a made-up web page and key: python testar_troca.py <PRM.exe> <scratch folder>
An antivirus that is on takes part in the test."""
import ctypes, functools, gzip, hashlib, http.server, os, shutil, subprocess, sys, threading, time, zipfile
from pathlib import Path
import compilar
prm, tmp = Path(sys.argv[1]), Path(sys.argv[2]).resolve(); APP = Path(__file__).resolve().parent; DIST = APP.parent / 'dist'; sha = lambda b: hashlib.sha256(b).hexdigest(); ok = True
def ps(c): return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', c], check=True, capture_output=True, encoding='utf-8').stdout.strip()
def check(what, good, saw=''):
    global ok; ok &= bool(good); print('ok  ' if good else 'FAIL', what, '' if good else saw, flush=True)
shutil.rmtree(tmp, ignore_errors=True); web = tmp / 'web'; web.mkdir(parents=True); src = tmp / 'src'; src.mkdir(); real = compilar.APP
key = ps("$r = New-Object Security.Cryptography.RSACryptoServiceProvider 2048; $r.PersistKeyInCsp = $false; $r.ToXmlString($true); $r.ToXmlString($false)").splitlines(); (tmp / 'key').write_text(key[0], 'utf-8')
def says(part):                                        # the words in the window of the app of this test
    u = ctypes.windll.user32; T = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p); out = []; u.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
    ids = {int(x) for x in ps(f"(Get-Process 'Refuge PT-BR' -EA SilentlyContinue | ? {{ $_.Path -like '*{part}*' }}).Id").split()}
    def one(h, _):
        b = ctypes.create_unicode_buffer(400); r = ctypes.c_size_t(); u.SendMessageTimeoutW(h, 13, 400, ctypes.addressof(b), 2, 1000, ctypes.addressof(r)); out.append(b.value); return 1
    def top(h, _):
        i = ctypes.c_ulong(); u.GetWindowThreadProcessId(ctypes.c_void_p(h), ctypes.byref(i))
        if i.value in ids and u.IsWindowVisible(ctypes.c_void_p(h)): one(h, 0); u.EnumChildWindows(ctypes.c_void_p(h), T(one), None)
        return 1
    u.EnumWindows(T(top), None); return ' | '.join(x for x in out if x)
def build(v, out):                                     # the same source with another version number
    for f in real.iterdir():
        if f.is_file(): shutil.copy(f, src)
    j = (real / 'Janela.cs').read_text('utf-8'); a = j.index('AssemblyVersion("') + 17; (src / 'Janela.cs').write_text(j.replace(j[a:j.index('"', a)], v), 'utf-8')
    subprocess.run([compilar.CSC, '/nologo', '/target:winexe', '/platform:x86', '/optimize+', '/utf8output', '/codepage:65001', '/define:TESTE', f'/out:{out}', f'/win32icon:{src / "icone.ico"}', f'/win32manifest:{src / "app.manifest"}',
        '/r:System.dll,System.Core.dll,System.Drawing.dll,System.Windows.Forms.dll,System.IO.Compression.dll', str(src / 'Nucleo.cs'), str(src / 'Janela.cs')], check=True)
f = dict(l.split('=', 1) for l in (DIST / 'versao.txt').read_text('utf-8').splitlines()); un = lambda n: gzip.decompress((DIST / f['versao'] / n).read_bytes()); asi = Path(sys.argv[3]).read_bytes() if len(sys.argv) > 3 else (APP.parent / 'modulo/ptbr.asi').read_bytes(); txt, cq = un('textos.gz'), un('conquistas.gz')
def man(v, m, app): return f'versao={v}\napp=0.0.1\nprograma={app}\nmodulo={sha(m)}\ntextos={sha(txt)}\nconquistas={sha(cq)}\nconquistas_de={f["conquistas_de"]}\npontos=\nnotas=teste\n'.encode()
def sign(p): ps(f"$r = New-Object Security.Cryptography.RSACryptoServiceProvider; $r.PersistKeyInCsp = $false; $r.FromXmlString([IO.File]::ReadAllText('{tmp / 'key'}')); [IO.File]::WriteAllBytes('{p.with_suffix('.sig')}', $r.SignData([IO.File]::ReadAllBytes('{p}'), 'SHA256'))")
build('0.9.0.0', tmp / 'old.exe'); build('0.9.1.0', tmp / 'new.exe'); asi2 = asi + b'\0' * 512; m2 = man('0.9.1', asi2, '0.9.1.0')
(web / 'versao.txt').write_bytes(m2); (web / 'v0.9.1').mkdir(); z = web / 'v0.9.1/Refuge-PT-BR.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as w: [w.writestr(n, b) for n, b in {'Refuge PT-BR.exe': (tmp / 'new.exe').read_bytes(), 'LEIA-ME PT-BR.txt': b'x', 'PTBR/capa.png': (APP / 'capa.png').read_bytes(), 'PTBR/conquistas.dat': cq, 'PTBR/ptbr.asi': asi2, 'PTBR/textos.dat': txt, 'PTBR/versao.txt': m2}.items()]
(web / 'programa.txt').write_bytes(f'programa=0.9.1\nzip={sha(z.read_bytes())}\n'.encode()); sign(web / 'versao.txt'); sign(web / 'programa.txt')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(web))); threading.Thread(target=srv.serve_forever, daemon=True).start()
env = {**os.environ, 'REFUGE_PTBR_ORIGEM': f'http://127.0.0.1:{srv.server_port}/', 'REFUGE_PTBR_CHAVE': key[1], 'REFUGE_PTBR_CLIQUE': '1'}
for name, away in (('app in the game folder', False), ('app in another folder', True)):
    base = tmp / ('longe' if away else 'junto'); game = base / 'Jogo com acentuação'; (game / 'System').mkdir(parents=True); shutil.copy(prm, game / 'PRM.exe'); (game / 'System/achievement_list_EN.lub').write_bytes(b'x')
    home = base / 'Transferências' if away else game; (home / 'PTBR').mkdir(parents=True); exe = home / 'Refuge PT-BR.exe'; shutil.copy(tmp / 'old.exe', exe)
    for n, b in {'capa.png': (APP / 'capa.png').read_bytes(), 'conquistas.dat': cq, 'textos.dat': txt, 'ptbr.asi': asi, 'versao.txt': man('0.9.0', asi, '0.9.0.0')}.items(): (home / 'PTBR' / n).write_bytes(b)
    began = time.time(); subprocess.Popen([str(exe), str(game)], env=env); on = game / 'ptbr.asi'; done = lambda: exe.exists() and exe.read_bytes() == (tmp / 'new.exe').read_bytes() and on.exists() and on.read_bytes() == asi2 and not Path(str(exe) + '.antigo').exists()
    for i in range(180):                                # a clean GitHub machine can be slow to open its first .NET window
        time.sleep(.5)
        try:
            if done(): break
        except OSError: pass
    took = time.time() - began; time.sleep(8); n = ps(f"@(Get-Process 'Refuge PT-BR' -EA SilentlyContinue | ? {{ $_.Path -like '*{base.name}*' }}).Count"); check(f'{name}: one click changes the app and the module ({took:.0f} s)', done() and n == '1', (n, says(base.name), 'new app' if exe.exists() and exe.read_bytes() == (tmp / 'new.exe').read_bytes() else 'old app', sorted(str(p.relative_to(base)) for p in base.rglob('*'))))
    ps(f"Get-Process 'Refuge PT-BR' -EA SilentlyContinue | ? {{ $_.Path -like '*{base.name}*' }} | Stop-Process -Force")            # only the one of this test
print('ALL OK' if ok else 'FAILED'); srv.shutdown()
