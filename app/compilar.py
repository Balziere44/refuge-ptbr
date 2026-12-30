"""Build the app from the two .cs files with the compiler that comes with Windows, and print its sum: python compilar.py [file.exe]
Another version of that compiler gives another sum; the one players get is built by GitHub."""
import hashlib, subprocess, sys
from pathlib import Path
APP = Path(__file__).resolve().parent; CSC = r'C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe'      # comes with Windows


def cs(out, *more):
    subprocess.run([CSC, '/nologo', '/target:winexe', '/platform:x86', '/optimize+', '/utf8output', '/codepage:65001', f'/out:{out}', f'/win32icon:{APP / "icone.ico"}', f'/win32manifest:{APP / "app.manifest"}',
        '/r:System.dll,System.Core.dll,System.Drawing.dll,System.Windows.Forms.dll,System.IO.Compression.dll', *more, str(APP / 'Nucleo.cs'), str(APP / 'Janela.cs')], check=True)
    subprocess.run([sys.executable, str(APP.parent / 'modulo/estavel.py'), str(out)], check=True)


if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'Refuge PT-BR.exe'); cs(out); print(hashlib.sha256(out.read_bytes()).hexdigest(), out)
