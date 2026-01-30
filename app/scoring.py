import numpy as np
import pandas as pd


def _minmax(s: pd.Series) -> pd.Series:
    s = pd.to_numeric(s, errors="coerce")
    if s.isna().all():
        return pd.Series(np.zeros(len(s)), index=s.index)
    mn, mx = s.min(), s.max()
    if mx == mn:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - mn) / (mx - mn)


def compute_scores(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()

    # --- VALUE (need): low grade => high value ---
    # FinalGrade is 0..20
    grade = pd.to_numeric(out["FinalGrade"], errors="coerce").fillna(0)
    out["value"] = 1.0 - (grade / 20.0)
    out["value"] = out["value"].clip(0, 1)

    # --- COMPLEXITY: absences + failures + low studytime + alcohol + goout ---
    abs_norm = _minmax(np.log1p(pd.to_numeric(out["absences"], errors="coerce").fillna(0)))
    fail_norm = _minmax(pd.to_numeric(out["failures"], errors="coerce").fillna(0))
    study_norm = _minmax(pd.to_numeric(out["studytime"], errors="coerce").fillna(0))  # 1..4
    goout_norm = _minmax(pd.to_numeric(out["goout"], errors="coerce").fillna(0))      # 1..5
    dalc_norm = _minmax(pd.to_numeric(out["Dalc"], errors="coerce").fillna(0))        # 1..5
    walc_norm = _minmax(pd.to_numeric(out["Walc"], errors="coerce").fillna(0))        # 1..5
    alcohol_norm = (dalc_norm + walc_norm) / 2.0

    # Weights (simple + editable)
    w_abs, w_fail, w_study_inv, w_alc, w_goout = 0.35, 0.25, 0.20, 0.15, 0.05

    out["complexity"] = (
        w_abs * abs_norm +
        w_fail * fail_norm +
        w_study_inv * (1.0 - study_norm) +
        w_alc * alcohol_norm +
        w_goout * goout_norm
    ).clip(0, 1)

    # --- Priority: top-right in scatter ---
    out["priority_score"] = (out["value"] * out["complexity"]).clip(0, 1)

    return out
