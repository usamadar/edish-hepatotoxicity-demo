from __future__ import annotations
import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

@dataclass
class HyCandidate:
    subject_id: str
    index_date: Optional[pd.Timestamp]
    max_alt_xuln: float
    max_ast_xuln: float
    max_tbil_xuln: float
    r_ratio: Optional[float]
    pattern: Optional[str]
    on_treatment: Optional[bool]

def classify_r_ratio(r: Optional[float], cfg: dict) -> Optional[str]:
    if r is None or np.isnan(r):
        return None
    if r >= cfg['r_ratio']['hepatocellular_gte']:
        return 'hepatocellular'
    if r <= cfg['r_ratio']['cholestatic_lte']:
        return 'cholestatic'
    return 'mixed'

def compute_r_ratio_at_onset(sub_df: pd.DataFrame, onset_ts: pd.Timestamp) -> Optional[float]:
    # nearest-in-time values at/near onset for ALT and ALP within +/- 3 days
    win = pd.Timedelta(days=3)
    near = sub_df[(sub_df['datetime'] >= onset_ts - win) & (sub_df['datetime'] <= onset_ts + win)]
    if near.empty:
        return None
    # Get ALT and ALP xULN around onset
    alt = near.loc[near['test_code']=='ALT', 'xuln']
    alp = near.loc[near['test_code']=='ALP', 'xuln']
    # If ALT missing, try AST for numerator according to spec fallback
    if alt.empty:
        alt = near.loc[near['test_code']=='AST', 'xuln']
    if alt.empty or alp.empty:
        return None
    return float(alt.iloc[-1] / alp.iloc[-1]) if alp.iloc[-1] != 0 else None

def detect_hepatic(labs: pd.DataFrame, ex: Optional[pd.DataFrame], cfg: dict) -> Dict[str, Any]:
    results: Dict[str, Any] = {
        'scatter_points': [],
        'hys_candidates': [],
        'badge_count': 0
    }

    if labs.empty:
        return results

    # Build per-subject metrics
    subjects = labs['subject_id'].unique().tolist()
    hy_candidates: List[HyCandidate] = []

    for sid in subjects:
        sub = labs[labs['subject_id'] == sid].copy()

        # peaks
        alt_max = sub.loc[sub['test_code']=='ALT', 'xuln'].max() if (sub['test_code']=='ALT').any() else np.nan
        ast_max = sub.loc[sub['test_code']=='AST', 'xuln'].max() if (sub['test_code']=='AST').any() else np.nan
        tb_max = sub.loc[sub['test_code']=='TBIL', 'xuln'].max() if (sub['test_code']=='TBIL').any() else np.nan

        # ALT/AST peak time
        enzyme = sub[sub['test_code'].isin(['ALT','AST'])].copy()
        enzyme['xuln_enzyme'] = enzyme['xuln']
        # prefer ALT when tied
        enzyme['rank'] = enzyme.apply(lambda r: r['xuln_enzyme'] + (0.0001 if r['test_code']=='ALT' else 0), axis=1)
        peak_row = enzyme.sort_values('rank', ascending=False).head(1)
        if not peak_row.empty:
            peak_time = peak_row['datetime'].iloc[0]
            peak_value = peak_row['xuln_enzyme'].iloc[0]
        else:
            peak_time = None
            peak_value = np.nan

        # bilirubin window: 0..hy_window_days after enzyme peak
        hy_window_days = int(cfg['hy_window_days'])
        tb_ok = False
        alp_low = False
        idx_date = None
        if peak_time is not None:
            tb = sub[sub['test_code']=='TBIL'][['datetime','xuln']].copy()
            tb = tb[(tb['datetime'] >= peak_time) & (tb['datetime'] <= peak_time + pd.Timedelta(days=hy_window_days))]
            if not tb.empty:
                tb_peak_row = tb.sort_values('xuln', ascending=False).head(1)
                if not tb_peak_row.empty:
                    tb_peak_val = tb_peak_row['xuln'].iloc[0]
                    tb_peak_time = tb_peak_row['datetime'].iloc[0]
                    tb_ok = tb_peak_val > cfg['hys_law']['tbil_xuln_gt']
                    idx_date = tb_peak_time

                    # ALP near bilirubin
                    win = pd.Timedelta(days=3)
                    alp = sub[(sub['test_code']=='ALP') & (sub['datetime'] >= tb_peak_time - win) & (sub['datetime'] <= tb_peak_time + win)]
                    if not alp.empty:
                        alp_val = alp['xuln'].iloc[-1]
                        alp_low = alp_val < cfg['hys_law']['alp_xuln_lt']
                    else:
                        alp_low = False  # conservative
        # Hy's Law criteria
        enzyme_ok = (not np.isnan(alt_max) and alt_max >= cfg['hys_law']['enzyme_xuln_gte']) or                     (not np.isnan(ast_max) and ast_max >= cfg['hys_law']['enzyme_xuln_gte'])
        hy_flag = bool(enzyme_ok and tb_ok and alp_low)

        # onset time (earliest abnormal enzyme >= ULN)
        abn = sub[(sub['test_code'].isin(['ALT','AST','ALP'])) & (sub['xuln'] >= 1.0)].sort_values('datetime')
        onset_ts = abn['datetime'].iloc[0] if not abn.empty else peak_time

        r_ratio = compute_r_ratio_at_onset(sub, onset_ts) if onset_ts is not None else None
        pattern = classify_r_ratio(r_ratio, cfg) if r_ratio is not None else None

        # on-treatment
        on_treat = None
        if ex is not None and not ex.empty:
            e = ex[ex['subject_id']==sid]
            if not e.empty and idx_date is not None:
                on_treat = any((row['dose_start'] <= idx_date) and (pd.isna(row['dose_end']) or idx_date <= row['dose_end']) for _, row in e.iterrows())

        hy_candidates.append(HyCandidate(
            subject_id=sid,
            index_date=idx_date,
            max_alt_xuln=float(alt_max) if not np.isnan(alt_max) else None,
            max_ast_xuln=float(ast_max) if not np.isnan(ast_max) else None,
            max_tbil_xuln=float(tb_max) if not np.isnan(tb_max) else None,
            r_ratio=float(r_ratio) if (r_ratio is not None and not np.isnan(r_ratio)) else None,
            pattern=pattern,
            on_treatment=on_treat
        ))

        # Scatter point (eDISH uses study maxima for ALT and TBIL)
        results['scatter_points'].append({
            'subject_id': sid,
            'alt_x': float(alt_max) if not np.isnan(alt_max) else None,
            'tbil_y': float(tb_max) if not np.isnan(tb_max) else None,
            'hy_candidate': hy_flag
        })

        if hy_flag:
            results['badge_count'] += 1

    # build hys_candidates table
    for h in hy_candidates:
        results['hys_candidates'].append({
            'subject_id': h.subject_id,
            'index_date': None if h.index_date is None else h.index_date.strftime('%Y-%m-%d'),
            'max_alt_xuln': h.max_alt_xuln,
            'max_ast_xuln': h.max_ast_xuln,
            'max_tbil_xuln': h.max_tbil_xuln,
            'r_ratio': h.r_ratio,
            'pattern': h.pattern,
            'on_treatment': h.on_treatment
        })

    return results
