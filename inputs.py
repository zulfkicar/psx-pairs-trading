"""Read daily PSX quotations from a local Business Recorder export."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

FIELDS = ["date","symbol","close","ldcp","turnover","average"]
STUDY_DIGEST = "aff64fd209c6ec2b929d8b5ca9a7a955fee0ac5eab05039d337e08967289aa11"


def verify_study(frame):
    ordered = frame.sort_values(["symbol","date"])
    rows = pd.util.hash_pandas_object(ordered,index=False).to_numpy("<u8")
    if hashlib.sha256(rows.tobytes()).hexdigest()!=STUDY_DIGEST:
        raise ValueError("Quotes differ from the study. Reconcile dates and symbols before saving.")


def clean(data):
    frame = data[FIELDS].copy()
    frame.date = pd.to_datetime(frame.date, errors="raise")
    if frame.date.isna().any() or not frame.date.eq(frame.date.dt.normalize()).all():
        raise ValueError("Expected daily session dates")
    frame = frame.loc[frame.date.between("2021-01-01","2024-12-31")].copy()
    frame.symbol = frame.symbol.astype("string").str.strip().str.upper()
    if frame.empty or frame.symbol.fillna("").eq("").any():
        raise ValueError("Missing quotations or symbol")
    for col in FIELDS[2:]:
        values = pd.to_numeric(frame[col],errors="raise").astype(float)
        if not np.isfinite(values).all() or (values<0).any():
            raise ValueError("Invalid "+col)
        frame[col] = values
    if (frame.turnover % 1 != 0).any():
        raise ValueError("Expected volume in shares")
    frame = frame.drop_duplicates()
    if frame.duplicated(["date","symbol"]).any():
        raise ValueError("Conflicting quotes: reconcile the source records first")
    # Retain flagged sessions with actual trades, as in the original study.
    frame["calendar"] = ~frame.date.isin(pd.to_datetime(
        ["2021-07-23","2023-07-27","2023-09-28","2024-09-16"]))
    return frame.rename(columns={"ldcp":"ref","turnover":"volume"}).reset_index(drop=True)


def historical(path):
    if Path(path).suffix.lower()==".csv":
        data = pd.read_csv(path, usecols=FIELDS, dtype={"symbol":"string"},keep_default_na=False)
    else:
        data = pd.read_parquet(path, columns=FIELDS)
    return clean(data)


def artificial():
    """Six sectors, one stationary spread, independent remaining random walks."""
    rng = np.random.default_rng(746)
    dates = pd.bdate_range("2021-01-01", "2024-12-31")
    names = [f"S{i:02}" for i in range(24)]
    common = rng.normal(0, .009, (len(dates), 6))
    walks = (rng.normal(0, .012, (len(dates), 24)) + common.repeat(4, axis=1)).cumsum(axis=0)
    noise = rng.normal(0, .012, len(dates))
    for i in range(1, len(dates)):
        noise[i] += .75 * noise[i-1]
    walks[:, 0] = .95 * walks[:, 1] + noise
    close = 100*np.exp(walks)
    volume = rng.integers(50000, 500000, close.shape)
    volume[::31, 20] = 0
    frame = pd.DataFrame(dict(date=dates.repeat(24), symbol=np.tile(names,len(dates)),
        close=close.ravel(), ref=np.vstack([np.full(24,100),close[:-1]]).ravel(),
        volume=volume.ravel(), average=close.ravel(), calendar=True))
    return frame, {name:f"Group {i//4}" for i,name in enumerate(names)}
