"""Make the zip of the version in dist/versao.txt, only from what is in this repository plus the two programs built from it:
python empacotar.py <Refuge PT-BR.exe> <ptbr.asi> <out.zip>      the package with the app
python empacotar.py - <ptbr.asi> <out.zip>                       the one without it: extracted over the game folder, it is already on
Every file but the app has to match the sum in the signed manifest."""
import gzip, hashlib, subprocess, sys, zipfile
from pathlib import Path
APP = Path(__file__).resolve().parent; DIST = APP.parent / 'dist'


def zipar(exe, asi, out):
    man = (DIST / 'versao.txt').read_bytes(); f = dict(l.split('=', 1) for l in man.decode().splitlines()); un = lambda n: gzip.decompress((DIST / f['versao'] / n).read_bytes())
    data = {'PTBR/conquistas.dat': un('conquistas.gz'), 'PTBR/textos.dat': un('textos.gz'), 'PTBR/versao.txt': man}; on = 'ptbr.asi' if exe == '-' else 'PTBR/ptbr.asi'
    if exe == '-': files = {'LEIA-ME PT-BR.txt': (APP / 'LEIA-ME-SIMPLES.txt').read_bytes(), on: Path(asi).read_bytes(), **data}
    else: files = {'Refuge PT-BR.exe': Path(exe).read_bytes(), 'LEIA-ME PT-BR.txt': (APP / 'LEIA-ME.txt').read_bytes(), 'PTBR/capa.png': (APP / 'capa.png').read_bytes(), on: Path(asi).read_bytes(), **data}
    for k, n in (('modulo', on), ('textos', 'PTBR/textos.dat'), ('conquistas', 'PTBR/conquistas.dat')):
        if hashlib.sha256(files[n]).hexdigest() != f[k]: raise SystemExit(f'{n} is not the one in the manifest')
    d = subprocess.run(['git', 'log', '-1', '--format=%cd', '--date=format:%Y %m %d %H %M %S'], cwd=APP, check=True, capture_output=True, text=True).stdout      # the commit's date, so the same commit gives the same zip
    with zipfile.ZipFile(out, 'w') as z:
        for n, b in files.items():
            i = zipfile.ZipInfo(n, tuple(map(int, d.split()))); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, b, compresslevel=9)
    return files


if __name__ == '__main__':
    for n, b in zipar(*sys.argv[1:4]).items(): print(hashlib.sha256(b).hexdigest(), n)
