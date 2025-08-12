from __future__ import annotations
import pandas as pd
import numpy as np

BILI_MGDL_PER_UMOLL = 1/17.1  # 1 µmol/L = 1/17.1 mg/dL

TEST_MAP = {
    'ALT': 'ALT',
    'ALAT': 'ALT',
    'AST': 'AST',
    'ASAT': 'AST',
    'ALP': 'ALP',
    'ALKPHOS': 'ALP',
    'BILI': 'TBIL',
    'TBIL': 'TBIL',
    'BILITOT': 'TBIL',
    'BILID': 'DBIL',
    'DBIL': 'DBIL',
    'GGT': 'GGT',
}

def _coalesce_cols(df: pd.DataFrame, target: str, candidates: list[str]) -> pd.Series:
    for c in candidates:
        if c in df.columns:
            s = df[c]
            # Normalize whitespace-only/empty to NA
            if s.dtype == object:
                s = s.replace(r'^\s*$', np.nan, regex=True)
            if s.notna().any():
                return s
    return pd.Series([np.nan]*len(df))

def standardize_labs(df: pd.DataFrame) -> pd.DataFrame:
    """Map incoming lab columns to canonical names and units.
    Expected canonical columns: subject_id, datetime, test_code, value, unit, uln
    Converts bilirubin to mg/dL internally if provided in µmol/L.
    """
    out = pd.DataFrame(index=df.index)

    out['subject_id'] = _coalesce_cols(df, 'subject_id', ['subject_id','USUBJID']).astype(str)
    out['datetime'] = pd.to_datetime(_coalesce_cols(df, 'datetime', ['datetime','LBDTC']), errors='coerce')

    raw_test = _coalesce_cols(df, 'test_code', ['test_code','LBTESTCD','LBTEST']).astype(str).str.upper().str.strip()
    out['test_code'] = raw_test.map(lambda x: TEST_MAP.get(x, x))

    out['value'] = pd.to_numeric(_coalesce_cols(df, 'value', ['value','LBSTRESN','LBORRES']), errors='coerce')
    out['unit'] = _coalesce_cols(df, 'unit', ['unit','LBSTRESU','LBORRESU']).astype(str).str.strip().str.lower()

    # ULN handling
    out['uln'] = pd.to_numeric(_coalesce_cols(df, 'uln', ['uln','LBSTNRHI']), errors='coerce')

    # Convert bilirubin to mg/dL if provided in µmol/L
    is_bili = out['test_code'].isin(['TBIL','DBIL'])
    bili_umol = is_bili & out['unit'].str.contains('µmol|umol', na=False)
    out.loc[bili_umol, 'value'] = out.loc[bili_umol, 'value'] * BILI_MGDL_PER_UMOLL
    out.loc[bili_umol, 'uln'] = out.loc[bili_umol, 'uln'] * BILI_MGDL_PER_UMOLL
    out.loc[is_bili, 'unit'] = 'mg/dL'

    # Enzymes -> U/L normalization: assume already U/L for this PoC
    out['xuln'] = out['value'] / out['uln']

    # Drop rows missing essentials
    out = out.dropna(subset=['subject_id','datetime','test_code','value','uln'])
    return out.sort_values(['subject_id','datetime'])
