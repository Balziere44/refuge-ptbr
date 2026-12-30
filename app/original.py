"""The English achievement file of a game folder: the one the game uses, or the copy the translation kept when it is installed there."""
from pathlib import Path


def conquistas(client):
    f = Path(client) / 'System/achievement_list_EN.lub'
    if b'\n--PTBR ' in f.read_bytes()[-20:]: f = Path(client) / 'PTBR/achievement_list_EN.lub'
    assert b'\n--PTBR ' not in f.read_bytes()[-20:], f'{f} is a translated file'
    return f
