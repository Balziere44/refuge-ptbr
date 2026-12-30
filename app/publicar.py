"""One command for a new version of the translation.

    python app/publicar.py 1.0.1 "what is new"             build and run every check, publish nothing
    python app/publicar.py 1.0.1 "what is new" --enviar    the same, then commit, push and wait until players can see it

A version with only new texts reaches the players by the app's Atualizar button. If ptbr.c or the app changed, the app asks them for the new zip."""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; F = ROOT / 'ferramentas'; PY = sys.executable; JOGO = Path(r'E:\Refuge')
send = '--enviar' in sys.argv; ver, nota = [a for a in sys.argv[1:] if a != '--enviar']
env = {**os.environ, 'PYTHONPATH': str(ROOT / 'pylib'), 'PYTHONIOENCODING': 'utf-8'}; low = subprocess.IDLE_PRIORITY_CLASS
bash = r'C:\Program Files\Git\bin\bash.exe'
v = lambda s: tuple(map(int, s.split('.')))
field = lambda text, k: next((l[len(k) + 1:] for l in text.splitlines() if l.startswith(k + '=')), '')
def git(*a, ok=True): return subprocess.run(['git', *a], cwd=ROOT, check=ok, capture_output=True, encoding='utf-8').stdout
def stop(why): sys.exit(f'STOPPED: {why}')
def run(*cmds, cwd=F):
    """all at the same time; the last line of each, and stop at the first that failed"""
    ps = [(c, subprocess.Popen(list(map(str, c)), cwd=cwd, env=env, creationflags=low, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')) for c in cmds]; outs = []
    for c, p in ps:
        o = p.communicate()[0]; outs.append(o); print(f'{Path(str(c[1])).name:20}', (o.strip().splitlines() or ['ok'])[-1][:150], flush=True)
        if p.returncode: print(o[-3000:]); stop(Path(str(c[1])).name)
    return outs

if not re.fullmatch(r'\d+\.\d+\.\d+', ver) or '\n' in nota or not nota: stop('version like 1.0.1 and a one-line note')
live = git('show', 'origin/main:dist/versao.txt', ok=False)
if live and v(ver) <= v(field(live, 'versao')): stop(f'{field(live, "versao")} is already published')
appver = lambda s: re.search(r'AssemblyVersion\("([\d.]+)"\)', s)[1]
if live and git('diff', '--name-only', 'origin/main', '--', 'app/Nucleo.cs', 'app/Janela.cs') and appver(git('show', 'origin/main:app/Janela.cs')) == appver((ROOT / 'app/Janela.cs').read_text('utf-8')): stop('the app changed: raise AssemblyVersion and AssemblyFileVersion in Janela.cs')

with tempfile.TemporaryDirectory() as t:
    run([bash, 'compilar.sh'], [bash, 'compilar_teste.sh'], cwd=ROOT / 'modulo')
    run([PY, 'montar.py'])
    o = run([PY, 'ver_n.py'], [PY, 'desvio.py'], [PY, 'confere_lua.py', Path(t) / 'lua'], [PY, 'casos.py'])
    if not o[0].startswith('0 problems') and '\n0 problems' not in o[0]: stop('ver_n.py')
    if o[1].strip(): stop('desvio.py: ' + o[1][:600])
    if ', 0 wrong' not in run([ROOT / 'modulo/teste.exe', 'casos.bin'], cwd=ROOT / 'modulo')[0]: stop('casos')
    env['TESTE'] = t; run([PY, 'montar_app.py', ver, nota], cwd=ROOT / 'app')
    ach = JOGO / 'PTBR/achievement_list_EN.lub'; ach = ach if ach.exists() else JOGO / 'System/achievement_list_EN.lub'
    # the install, update and remove code is tested when it changed; an antivirus may stop teste.exe, and then a person decides
    if live and not git('diff', '--name-only', 'origin/main', '--', 'app/Nucleo.cs', 'app/testar_app.py', 'modulo/ptbr.c'): print('testar_app.py        skipped: that code is the one already published')
    elif 'ALL OK' not in run([PY, 'testar_app.py', Path(t) / 'teste.exe', JOGO / 'PRM.exe', ach, Path(t) / 'jogo'], cwd=ROOT / 'app')[0]: stop('testar_app.py')
now = (ROOT / 'dist/versao.txt').read_text('utf-8'); sha = lambda b: hashlib.sha256(b).hexdigest(); z = zipfile.ZipFile(ROOT / 'Refuge-PT-BR.zip'); un = lambda n: gzip.decompress((ROOT / 'dist' / ver / n).read_bytes())
if z.read('PTBR/versao.txt').decode() != now or any(field(now, k) != sha(b) for k, b in (('modulo', z.read('PTBR/ptbr.asi')), ('textos', z.read('PTBR/textos.dat')), ('conquistas', z.read('PTBR/conquistas.dat')), ('textos', un('textos.gz')), ('conquistas', un('conquistas.gz')))): stop('the zip, dist/ and the manifest do not agree')
if live: print('players:', 'the app asks for the new zip' if any(field(live, k) != field(now, k) for k in ('modulo', 'app')) else 'the Atualizar button is enough')
if not send: print(f'{ver} is ready and tested, nothing was published'); sys.exit()

for d in sorted((d for d in (ROOT / 'dist').iterdir() if d.is_dir()), key=lambda d: v(d.name))[:-2]: shutil.rmtree(d)         # the one before stays for who is downloading now
git('add', '-A'); git('commit', '-m', f'Version {ver}: {nota}'); git('push', 'origin', 'main'); print('pushed', flush=True)
for i in range(40):
    try:
        with urllib.request.urlopen(f'https://raw.githubusercontent.com/Balziere44/refuge-ptbr/main/dist/versao.txt?t={time.time()}', timeout=15) as r:
            if r.read().decode() == now: print(f'{ver} is live'); break
    except OSError: pass
    time.sleep(10)
else: stop('pushed, but GitHub still serves the old version; look again in a few minutes')
# GitHub builds the programs from the source and puts its own zip in Releases (.github/workflows/release.yml); only the app may differ from the one built here, by the compiler version
for i in range(40):
    try:
        with urllib.request.urlopen(f'https://github.com/Balziere44/refuge-ptbr/releases/download/v{ver}/Refuge-PT-BR.zip', timeout=30) as r: b = r.read()
        g = zipfile.ZipFile(io.BytesIO(b))
        if g.namelist() != z.namelist() or any(g.read(n) != z.read(n) for n in g.namelist() if n != 'Refuge PT-BR.exe'): stop('the zip in Releases is not this version')
        z.close(); (ROOT / 'Refuge-PT-BR.zip').write_bytes(b); print(f'v{ver} is in Releases', sha(b)); sys.exit()
    except OSError: pass
    time.sleep(10)
stop('the release did not come out; see https://github.com/Balziere44/refuge-ptbr/actions')
