import pandas as pd
from pathlib import Path
from typing import List

def combine_zvonko_excels(file_paths: List[Path]) -> pd.DataFrame:
    frames = []
    for p in file_paths:
        df = pd.read_excel(p)
        if df.shape[1] > 23:
            sub = df.iloc[:, [8, 14, 22]].copy()
            sub.columns = ['track_title', 'isrc', 'amount']
            frames.append(sub)
    if not frames:
        return pd.DataFrame(columns=['track_title','isrc','amount'])
    big = pd.concat(frames, ignore_index=True)
    agg = big.groupby(['track_title','isrc'], as_index=False).sum(numeric_only=True)
    return agg
