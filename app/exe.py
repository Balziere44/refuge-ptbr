"""The app already published goes in the next zip while its source is the same: each build gives another file, and an antivirus verdict is tied to the file.
python exe.py                          the sum of the source of the app
python exe.py <zip> <out.exe>          takes the app out of a published zip; it has to be the one app/exe.txt names
python exe.py <zip>                    writes app/exe.txt for the app of that zip"""
import hashlib, sys, zipfile
from pathlib import Path
APP = Path(__file__).resolve().parent; TXT = APP / 'exe.txt'; sha = lambda b: hashlib.sha256(b).hexdigest()


def fonte():
    return sha(b''.join((APP / n).read_bytes().replace(b'\r\n', b'\n') if n != 'icone.ico' else (APP / n).read_bytes() for n in ('Nucleo.cs', 'Janela.cs', 'app.manifest', 'icone.ico')))


def fixar(pacote): TXT.write_text(f"exe={sha(zipfile.ZipFile(pacote).read('Refuge PT-BR.exe'))}\nfonte={fonte()}\n", 'utf-8', newline='\n')


if __name__ == '__main__':
    if len(sys.argv) == 1: print(fonte())
    elif len(sys.argv) == 2: fixar(sys.argv[1])
    else:
        b = zipfile.ZipFile(sys.argv[1]).read('Refuge PT-BR.exe')
        if f'exe={sha(b)}' not in TXT.read_text('utf-8').splitlines(): raise SystemExit('the app in that zip is not the one in app/exe.txt')
        Path(sys.argv[2]).write_bytes(b); print(sha(b), 'the app already published')
