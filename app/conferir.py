"""The zip holds the seven files it should and nothing else, each one equal to what this repository gives:
python conferir.py Refuge-PT-BR.zip <app built from source> <ptbr.asi built from source>"""
import gzip, hashlib, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; z = zipfile.ZipFile(sys.argv[1]); man = (ROOT / 'dist/versao.txt').read_bytes()
f = dict(l.split('=', 1) for l in man.decode().splitlines()); sha = lambda b: hashlib.sha256(b).hexdigest(); un = lambda n: gzip.decompress((ROOT / 'dist' / f['versao'] / n).read_bytes())
want = {'Refuge PT-BR.exe': Path(sys.argv[2]).read_bytes(), 'PTBR/ptbr.asi': Path(sys.argv[3]).read_bytes(), 'PTBR/versao.txt': man, 'PTBR/textos.dat': un('textos.gz'),
    'PTBR/conquistas.dat': un('conquistas.gz'), 'PTBR/capa.png': (ROOT / 'app/capa.png').read_bytes(), 'LEIA-ME PT-BR.txt': (ROOT / 'app/LEIA-ME.txt').read_bytes()}
bad = [n for n in want if n not in z.namelist() or z.read(n) != want[n]] + [n for n in z.namelist() if z.namelist().count(n) > 1 or n not in want]
bad += [k for k, n in (('modulo', 'PTBR/ptbr.asi'), ('textos', 'PTBR/textos.dat'), ('conquistas', 'PTBR/conquistas.dat')) if f[k] != sha(want[n])]
if bad: sys.exit('NOT THE SAME: ' + ', '.join(bad))
print(len(want), 'files, all as they should be')
