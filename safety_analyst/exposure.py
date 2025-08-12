from __future__ import annotations
import pandas as pd
import numpy as np

def standardize_exposure(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out['subject_id'] = df.get('subject_id', df.get('USUBJID')).astype(str)
    out['dose_start'] = pd.to_datetime(df.get('dose_start', df.get('EXSTDTC')), errors='coerce')
    out['dose_end'] = pd.to_datetime(df.get('dose_end', df.get('EXENDTC')), errors='coerce')
    if 'treatment' in df.columns:
        out['treatment'] = df['treatment'].astype(str)
    elif 'EXTRT' in df.columns:
        out['treatment'] = df['EXTRT'].astype(str)
    else:
        out['treatment'] = np.nan
    out = out.dropna(subset=['subject_id','dose_start'])
    return out.sort_values(['subject_id','dose_start'])
