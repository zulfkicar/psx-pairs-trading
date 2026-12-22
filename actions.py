"""Retrospective audit only. No signal inputs or automatic adjustments."""
from pathlib import Path

import pandas as pd

from reconcile import check_terms
from inputs import historical

# Original formation ranking, in vendor codes (including stocks with no resets).
UNIVERSE = """TRG ATRL LUCK UNITY AVN NETSOL OGDC NRL GGL PSO TPLP DGKC MLCF TELE HBL HUBC
EPCL PPL UBL EFERT SYS PIOC PRL ENGRO MEBL TREET SNGP CNERGY PAEL POL ISL FFC
CHCC MCB SEARL GHNI KAPCO PSMC HUMNL NML INIL FCCL MUGHAL NCL LOTCHEM ANL ASL
MARI TGL HCAR GGGL WTL GATM FFL WAVES FFBL GAL MTL BAFL WAFI TPL HTL KEL
PIBTL FLYNG ASTL BAHL JSCL BOP ILP ASC OCTOPUS FABL SAZEW CPHL PTC INDU AGHA
IMAGE KOHC TOMCL NBP APL FNEL FCEPL STPL AGP CEPB POWER LOADS LCI BGL DCL PSX
SSGC DOL NATF PTL NRSL FEROZ""".split()
KEY = ["date", "symbol"]
TERMS = ["cash", "rights", "subscription", "multiplier"]
COLUMNS = KEY + ["status", "evidence", "reason"] + TERMS


def resets(quotes):
    """Compare each traded session to the last active close, including across gaps."""
    data = quotes.loc[quotes.symbol.isin(UNIVERSE) &
                      quotes.date.between("2021-01-01", "2024-12-31")]
    if data.duplicated(KEY).any():
        raise ValueError("Duplicate daily quotation")
    active = data.loc[(data.volume > 0) & (data.close > 0)].sort_values(KEY).copy()
    active["prior"] = active.groupby("symbol").close.shift()
    return active.loc[(active.ref > 0) & ((active.prior-active.ref).abs() > .005),
                      KEY + ["prior", "ref"]]


def audit(quotes, ledger=None):
    """Return the complete dated ledger after checking coverage and entitlement math."""
    if ledger is None:
        ledger = pd.read_csv(Path(__file__).with_name("actions.csv"), parse_dates=["date"])
    if list(ledger) != COLUMNS or not ledger.status.isin(["verified", "unexplained"]).all():
        raise ValueError("Invalid reset ledger schema or status")
    if set(UNIVERSE).difference(quotes.symbol):
        raise ValueError("Missing study stocks")
    panel = resets(quotes)
    if not panel[KEY].merge(ledger[KEY], how="outer", validate="1:1",
                            indicator=True)._merge.eq("both").all():
        raise ValueError("Reset coverage differs")
    if ledger[["reason", "evidence"]].fillna("").apply(lambda s: s.str.strip().eq("")).any().any():
        raise ValueError("Missing evidence or classification")
    ok = ledger.status.eq("verified")
    if ledger.loc[~ok, TERMS].notna().any().any():
        raise ValueError("Unexplained reset has actionable terms")
    verified = ledger.loc[ok]
    if not check_terms(panel, verified).matched.all():
        raise ValueError("Entitlement does not reproduce reference")
    return ledger.copy()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quotes")
    print(audit(historical(parser.parse_args().quotes)).status.value_counts())
