from pathlib import Path
BASE = Path('/data/License')
CONTRACTS = BASE / 'Contracts'
FORMS = BASE / 'Forms'
REPORTS = BASE / 'Reports'

def ensure_tree():
    for p in [BASE, CONTRACTS, FORMS, REPORTS]:
        p.mkdir(parents=True, exist_ok=True)

def song_folder(song_title: str, author: str) -> Path:
    def safe(s): return ''.join(c if c.isalnum() or c in ' ._-‘’' else '_' for c in (s or 'unknown'))
    folder = CONTRACTS / f"{safe(song_title)}_{safe(author)}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder
