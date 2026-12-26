#!/usr/bin/python3
"""Controle de Som • KDE. A interface, o mixer e o MIDI usam um único processo."""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent/'lib'))
os.umask(0o077)

from janela import main
if __name__ == '__main__':
    sys.exit(main())
