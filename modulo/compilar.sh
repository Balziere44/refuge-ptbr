#!/bin/bash
# Builds ptbr.asi (32-bit), the same bytes every time: another sum would make every player fetch the zip again. PYTHONPATH must reach a folder with ziglang.
set -e; cd "$(dirname "$0")"
I=$(python -c "import ziglang,os;print(os.path.dirname(ziglang.__file__).replace(chr(92),'/'))")/lib/libc/include
python -m ziglang rc //c65001 //fo ptbr.res ptbr.rc 2>/dev/null || python -m ziglang rc -c65001 -fo ptbr.res ptbr.rc
python -m ziglang cc -target x86-windows-gnu -shared -Os -fno-builtin -nostdlib -isystem "$I/any-windows-any" -D__MSVCRT_VERSION__=0xE00 -D_WIN32_WINNT=0x601 -Wall -fno-stack-protector $X -o "${1:-ptbr.asi}" ptbr.c ptbr.res -lkernel32 -Wl,-e,DllMain -s "${@:2}"
python estavel.py "${1:-ptbr.asi}"; rm -f *.pdb *.lib *.res; ls -la "${1:-ptbr.asi}"
