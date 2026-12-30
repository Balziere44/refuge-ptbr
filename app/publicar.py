"""One command for a new version of the translation.

    python app/publicar.py 1.0.1 "what is new"             build and run every check, publish nothing
    python app/publicar.py 1.0.1 "what is new" --enviar    the same, then GitHub builds the release, and the players see it

    python app/publicar.py --zip                           the version that is live, as a new package in Releases; the older packages are removed after it is there

A version with only new texts goes to main and reaches the players by the app's Atualizar button. Releases keeps the zip it has: every build of the app gives
another file, and an antivirus verdict is tied to the file. If ptbr.c or the app changed, GitHub builds the zip, tries it against Defender and puts it in Releases;
its sum is signed here after that, and the same button brings it."""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path
from original import conquistas
import exe
ROOT = Path(__file__).resolve().parents[1]; F = ROOT / 'ferramentas'; PY = sys.executable; JOGO = Path(r'E:\Refuge')
pack = '--zip' in sys.argv; send = pack or '--enviar' in sys.argv; ver, nota = ('', '') if pack else [a for a in sys.argv[1:] if a != '--enviar']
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

live = git('show', 'origin/main:dist/versao.txt', ok=False)
if pack: ver, nota = field(live, 'versao'), field(live, 'notas')
if not re.fullmatch(r'\d+\.\d+\.\d+', ver) or '\n' in nota or not nota: stop('version like 1.0.1 and a one-line note')
if live and not pack and v(ver) <= v(field(live, 'versao')): stop(f'{field(live, "versao")} is already published')
appver = lambda s: re.search(r'AssemblyVersion\("([\d.]+)"\)', s)[1]
if live and git('diff', '--name-only', 'origin/main', '--', 'app/Nucleo.cs', 'app/Janela.cs') and appver(git('show', 'origin/main:app/Janela.cs')) == appver((ROOT / 'app/Janela.cs').read_text('utf-8')): stop('the app changed: raise AssemblyVersion and AssemblyFileVersion in Janela.cs')

if not pack:
  with tempfile.TemporaryDirectory() as t:
    run([bash, 'compilar.sh'], [bash, 'compilar_teste.sh'], cwd=ROOT / 'modulo')
    run([PY, 'montar.py'])
    o = run([PY, 'ver_n.py'], [PY, 'desvio.py'], [PY, 'confere_lua.py', Path(t) / 'lua'], [PY, 'casos.py'])
    if not o[0].startswith('0 problems') and '\n0 problems' not in o[0]: stop('ver_n.py')
    if o[1].strip(): stop('desvio.py: ' + o[1][:600])
    if ', 0 wrong' not in run([ROOT / 'modulo/teste.exe', 'casos.bin'], cwd=ROOT / 'modulo')[0]: stop('casos')
    env['TESTE'] = t; run([PY, 'montar_app.py', ver, nota], cwd=ROOT / 'app')
    ach = conquistas(JOGO)
    # the install, update and remove code is tested when it changed; an antivirus may stop teste.exe, and then a person decides
    if live and not git('diff', '--name-only', 'origin/main', '--', 'app/Nucleo.cs', 'app/Janela.cs', 'app/testar_app.py', 'app/testar_troca.py', 'modulo/ptbr.c'): print('testar_app.py        skipped: that code is the one already published')
    else:
        o = run([PY, 'testar_app.py', Path(t) / 'teste.exe', JOGO / 'PRM.exe', ach, Path(t) / 'jogo'], [PY, 'testar_troca.py', JOGO / 'PRM.exe', Path(t) / 'troca'], cwd=ROOT / 'app')
        if any('ALL OK' not in x for x in o): stop('testar_app.py or testar_troca.py')
now = (ROOT / 'dist/versao.txt').read_text('utf-8'); sha = lambda b: hashlib.sha256(b).hexdigest(); z = zipfile.ZipFile(ROOT / 'Refuge-PT-BR.zip'); un = lambda n: gzip.decompress((ROOT / 'dist' / ver / n).read_bytes())
if z.read('PTBR/versao.txt').decode() != now or any(field(now, k) != sha(b) for k, b in (('modulo', z.read('PTBR/ptbr.asi')), ('textos', z.read('PTBR/textos.dat')), ('conquistas', z.read('PTBR/conquistas.dat')), ('textos', un('textos.gz')), ('conquistas', un('conquistas.gz')))): stop('the zip, dist/ and the manifest do not agree')
if live: print('players:', 'apps older than ' + field(now, 'app') + ' ask for the new zip; for the others the Atualizar button is enough')
only = not pack and bool(live) and all(field(now, k) == field(live, k) for k in ('modulo', 'app', 'programa')) and not git('diff', '--name-only', 'origin/main', '--', 'app/Nucleo.cs', 'app/Janela.cs', 'modulo/ptbr.c')
print('kind:', 'only texts, the zip in Releases stays as it is' if only else 'a new zip, built and tried by GitHub')
if not send: print(f'{ver} is ready and tested, nothing was published'); sys.exit()

for d in sorted((d for d in (ROOT / 'dist').iterdir() if d.is_dir()), key=lambda d: v(d.name))[:-2]: shutil.rmtree(d)         # the one before stays for who is downloading now
if only: git('add', '-A'); git('commit', '--allow-empty', '-m', f'Version {ver}: {nota}'); git('push', 'origin', 'HEAD:main')
else:
    # the tag first: GitHub builds the zip, tries it against Defender and puts it in Releases. main, where the players' apps look, moves only after that.
    git('add', '-A'); git('commit', '--allow-empty', '-m', f'Version {ver}: {nota}'); git('tag', '-f', f'v{ver}'); git('push', '-f', 'origin', f'refs/tags/v{ver}'); print('tag pushed, GitHub is building', flush=True)
    url = f'https://github.com/Balziere44/refuge-ptbr/releases/download/v{ver}/Refuge-PT-BR.zip'; time.sleep(120); b = None
    for i in range(40):
        try:
            with urllib.request.urlopen(url, timeout=30) as r: b = r.read()
            break
        except OSError: time.sleep(10)
    if not b: stop('the release did not come out, and nothing changed for the players; see https://github.com/Balziere44/refuge-ptbr/actions')
    g = zipfile.ZipFile(io.BytesIO(b))
    if sorted(g.namelist()) != sorted(z.namelist()) or any(g.read(n) != z.read(n) for n in g.namelist() if n != 'Refuge PT-BR.exe'): stop('the zip in Releases is not this version')       # the app may differ, by the compiler version
    if f'fonte={exe.fonte()}' in exe.TXT.read_text('utf-8') and f"exe={sha(g.read('Refuge PT-BR.exe'))}" not in exe.TXT.read_text('utf-8'): stop('the app did not change, but the one in Releases is another file')
    if git('ls-remote', 'origin', f'refs/tags/v{ver}').split()[0] != git('rev-parse', 'HEAD').strip(): stop('the tag on GitHub is not this commit')
    z.close(); (ROOT / 'Refuge-PT-BR.zip').write_bytes(b); exe.fixar(ROOT / 'Refuge-PT-BR.zip'); print(f'v{ver} is in Releases', sha(b), flush=True)
    p = ROOT / 'dist/programa.txt'; p.write_text(f'programa={ver}\nzip={sha(b)}\n', 'utf-8', newline='\n'); subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(ROOT / 'app/assinar.ps1'), str(p)], check=True)
    git('add', '-A'); git('commit', '-m', f'The signed sum of the {ver} package'); git('push', 'origin', 'HEAD:main')
print('pushed', flush=True)
for i in range(40):
    try:
        if all(urllib.request.urlopen(f'https://raw.githubusercontent.com/Balziere44/refuge-ptbr/main/dist/{n}?t={time.time()}', timeout=15).read() == (ROOT / 'dist' / n).read_bytes() for n in ('versao.txt', 'versao.sig', 'programa.txt', 'programa.sig')): print(f'{ver} is live'); sys.exit()
    except OSError: pass
    time.sleep(10)
stop('pushed, but GitHub still serves the old version; look again in a few minutes')
