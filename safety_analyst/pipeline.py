from __future__ import annotations
import pandas as pd
import yaml
from typing import Dict, Any, Optional

from .standardize import standardize_labs
from .exposure import standardize_exposure
from .modules_hepatic import detect_hepatic

def analyze_hepatic(labs_df: pd.DataFrame, exposure_df: Optional[pd.DataFrame], rules_path: str) -> Dict[str, Any]:
    with open(rules_path, 'r', encoding='utf-8') as f:
        cfg = yaml.safe_load(f)

    labs = standardize_labs(labs_df)
    ex = None
    if exposure_df is not None:
        ex = standardize_exposure(exposure_df)

    result = detect_hepatic(labs, ex, cfg)
    # include thresholds for the front-end lines
    result['thresholds'] = {
        'alt3': cfg['screening']['alt_xuln_and_tbil_xuln']['alt_xuln_gte'],
        'alt5': cfg['screening']['alt_xuln_gte'],
        'tbil2': cfg['screening']['alt_xuln_and_tbil_xuln']['tbil_xuln_gt']
    }
    return result
