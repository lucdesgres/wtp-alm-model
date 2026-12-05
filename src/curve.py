"""EUR risk-free curve: loader, spline interpolation, zero prices and forwards."""
import calendar
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline



def read_eiopa_export(path, column="Euro", sheet="RFR_spot_no_VA"):
    """Read a monthly EIOPA RFR workbook (*_Term_Structures.xlsx) or a maturity,spot_rate CSV.

    Spot rates are annually compounded decimals, as EIOPA publishes them.
    """
    path = Path(path)
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        raw = pd.read_excel(path, sheet_name=sheet, header=None)
        hits = [(r, c) for r in range(10) for c in range(raw.shape[1]) if raw.iat[r, c] == column]
        if not hits:
            raise ValueError(f"column {column!r} not found in sheet {sheet!r}")
        c = hits[0][1]
        mat = pd.to_numeric(raw.iloc[:, 1], errors="coerce")
        rate = pd.to_numeric(raw.iloc[:, c], errors="coerce")
        # rows above the term structure hold metadata (LLP, UFR, ...): maturity is in column 1 only below it
        start = next(i for i in range(len(raw)) if mat.iat[i] == 1 and pd.notna(rate.iat[i]))
        keep = mat.iloc[start:].notna() & rate.iloc[start:].notna()
        df = pd.DataFrame({"maturity": mat.iloc[start:][keep].astype(int),
                           "spot_rate": rate.iloc[start:][keep]})
    df = df[["maturity", "spot_rate"]].sort_values("maturity").reset_index(drop=True)
    if df.isna().any().any() or not df.maturity.is_unique or df.spot_rate.abs().max() > 0.25:
        raise ValueError("invalid curve: expected unique maturities and decimal rates")
    return df


def curve_date(path, column="Euro", sheet="RFR_spot_no_VA"):
    """Valuation date, read from the EIOPA column code such as EUR_30_11_2026_SWP_..."""
    if Path(path).suffix.lower() == ".csv":
        return "unknown date"
    head = pd.read_excel(path, sheet_name=sheet, header=None, nrows=6)
    for value in head.to_numpy().ravel():
        match = re.match(r"EUR_(\d{2})_(\d{2})_(\d{4})_", str(value))
        if match:
            day, month, year = (int(g) for g in match.groups())
            return f"{day} {calendar.month_name[month]} {year}"
    return "unknown date"


class Curve:
    """Cubic spline through -ln P(0,T) = T ln(1+s_T), with P(0,0)=1."""

    def __init__(self, maturities, spot_rates):
        self.maturities = np.asarray(maturities, float)
        self.spot_rates = np.asarray(spot_rates, float)
        t = np.r_[0.0, self.maturities]
        y = np.r_[0.0, self.maturities * np.log1p(self.spot_rates)]
        self._g = CubicSpline(t, y, bc_type="natural")
        self.max_maturity = t[-1]

    @classmethod
    def from_file(cls, path):
        df = read_eiopa_export(path)
        return cls(df.maturity, df.spot_rate)

    def _check(self, T):
        T = np.asarray(T, float)
        if np.any(T < 0) or np.any(T > self.max_maturity):
            raise ValueError("maturity outside curve range")
        return T

    def price(self, T):
        """Market zero-coupon price P^M(0,T)."""
        return np.exp(-self._g(self._check(T)))

    def forward(self, T):
        """Instantaneous forward f^M(0,T) = -d ln P / dT."""
        return self._g(self._check(T), 1)

    def forward_derivative(self, T):
        return self._g(self._check(T), 2)

    def spot(self, T):
        """Annually compounded spot rate."""
        T = self._check(T)
        return np.expm1(self._g(T) / T)
