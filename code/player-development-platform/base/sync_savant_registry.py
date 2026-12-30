#!/usr/bin/env python3
"""
MLB Player Development Platform v3.1 / offline review
Checks the bundled 2026 snapshot and conversion cohort with NumPy and SQLite
or DuckDB. The JSON contains checksums over selected columns. This offline
check establishes consistency only. The live importer in the pasted draft
mixed fixed fields with downloaded values and is excluded from this review.

Usage
    python sync_savant_registry.py --verify
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

try:
    import duckdb  # Optional high-performance analytical SQL engine
    HAS_DUCKDB = True
except ImportError:
    HAS_DUCKDB = False

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS raw_statcast_pitches (
    pitch_uid TEXT PRIMARY KEY,
    game_year INTEGER NOT NULL,
    game_pk INTEGER NOT NULL,
    pitcher_id INTEGER NOT NULL,
    batter_id INTEGER NOT NULL,
    pitch_type TEXT,
    release_speed REAL,
    release_extension REAL,
    pfx_x REAL,
    pfx_z REAL,
    launch_speed REAL,
    launch_angle REAL,
    bb_type TEXT,
    description TEXT,
    events TEXT,
    is_bunt INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS verified_player_season_registry (
    player_key TEXT PRIMARY KEY,
    mlbam_id INTEGER NOT NULL UNIQUE,
    fangraphs_id INTEGER NOT NULL,
    player_name TEXT NOT NULL,
    team TEXT NOT NULL,
    season INTEGER NOT NULL,
    role_type TEXT NOT NULL CHECK (role_type IN ('PITCHER', 'HITTER')),
    pitches INTEGER NOT NULL CHECK (pitches > 0),
    pa_or_tbf INTEGER NOT NULL CHECK (pa_or_tbf > 0),
    comp_bbe INTEGER NOT NULL CHECK (comp_bbe >= 0),
    bunt_bbe INTEGER NOT NULL CHECK (bunt_bbe >= 0),
    avg_ev_comp REAL NOT NULL CHECK (avg_ev_comp BETWEEN 70.0 AND 105.0),
    k_pct REAL NOT NULL CHECK (k_pct BETWEEN 0.0 AND 100.0),
    bb_pct REAL NOT NULL CHECK (bb_pct BETWEEN 0.0 AND 100.0),
    barrel_pct REAL NOT NULL CHECK (barrel_pct BETWEEN 0.0 AND 100.0),
    hard_hit_pct REAL NOT NULL CHECK (hard_hit_pct BETWEEN 0.0 AND 100.0),
    bat_speed REAL,
    swing_length REAL,
    sprint_speed REAL CHECK (sprint_speed IS NULL OR sprint_speed BETWEEN 22.0 AND 32.0),
    canonical_fip REAL,
    wrc_plus INTEGER,
    CONSTRAINT chk_hawk_eye_bat_tracking_era CHECK (
        season >= 2024 OR (bat_speed IS NULL AND swing_length IS NULL)
    )
);
"""

# 2026 snapshot supplied with the prototype. See README for scope.
SNAPSHOT_2026_RECORDS: Dict[str, Dict[str, Any]] = {
    "scott": {
        "mlbamId": 681035,
        "fangraphsId": 30107,
        "name": "Christian Scott",
        "team": "NYM",
        "season": 2026,
        "role": "PITCHER",
        "pitches": 1964,
        "paOrTbf": 474,
        "ip": 110.0,
        "so": 134,
        "bb": 47,
        "hbp": 9,
        "hr": 12,
        "kPct": 28.3,
        "bbPct": 9.9,
        "compBbe": 284,
        "buntBbe": 7,
        "avgEvComp": 86.8,
        "hardHitPct": 34.5,
        "barrelPct": 6.3,
        "ffVelo": 95.4,
        "extension": 7.0,
        "batSpeed": None,
        "swingLength": None,
        "sprintSpeed": None,
        "canonicalFip": 3.61,
        "wrcPlus": None,
    },
    "slaten": {
        "mlbamId": 686580,
        "fangraphsId": 25648,
        "name": "Justin Slaten",
        "team": "BOS",
        "season": 2026,
        "role": "PITCHER",
        "pitches": 508,
        "paOrTbf": 137,
        "ip": 94 / 3,
        "so": 39,
        "bb": 8,
        "hbp": 0,
        "hr": 4,
        "kPct": 28.5,
        "bbPct": 5.8,
        "compBbe": 90,
        "buntBbe": 1,
        "avgEvComp": 88.3,
        "hardHitPct": 36.7,
        "barrelPct": 4.4,
        "ffVelo": 96.8,
        "extension": 6.9,
        "batSpeed": None,
        "swingLength": None,
        "sprintSpeed": None,
        "canonicalFip": 3.04,
        "wrcPlus": None,
    },
    "delauter": {
        "mlbamId": 800050,
        "fangraphsId": 32127,
        "name": "Chase DeLauter",
        "team": "CLE",
        "season": 2026,
        "role": "HITTER",
        "pitches": 2144,
        "paOrTbf": 559,
        "ip": None,
        "so": 82,
        "bb": 60,
        "hbp": 1,
        "hr": 16,
        "kPct": 14.7,
        "bbPct": 10.7,
        "compBbe": 413,
        "buntBbe": 0,
        "avgEvComp": 91.4,
        "hardHitPct": 46.3,
        "barrelPct": 6.3,
        "ffVelo": None,
        "extension": None,
        "batSpeed": 71.5,
        "swingLength": 7.2,
        "sprintSpeed": 26.8,
        "canonicalFip": None,
        "wrcPlus": 131,
    },
    "bazzana": {
        "mlbamId": 683953,
        "fangraphsId": 34967,
        "name": "Travis Bazzana",
        "team": "CLE",
        "season": 2026,
        "role": "HITTER",
        "pitches": 2085,
        "paOrTbf": 517,
        "ip": None,
        "so": 107,
        "bb": 56,
        "hbp": 7,
        "hr": 15,
        "kPct": 20.7,
        "bbPct": 10.8,
        "compBbe": 342,
        "buntBbe": 5,
        "avgEvComp": 87.6,
        "hardHitPct": 36.2,
        "barrelPct": 5.2,
        "ffVelo": None,
        "extension": None,
        "batSpeed": 69.8,
        "swingLength": 7.3,
        "sprintSpeed": 28.3,
        "canonicalFip": None,
        "wrcPlus": 110,
    },
}


def fnv1a_32_hex(payload: str) -> str:
    """Deterministic FNV-1a 32-bit digest matching synchronous TypeScript client verification."""
    h = 0x811C9DC5
    for ch in payload.encode("utf-8"):
        h ^= ch
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def compute_canonical_fip(
    k_pct: float, bb_pct: float, hbp_pct: float, hr_bf_pct: float, bf_ip: float, c_fip: float = 3.102
) -> float:
    hr_ip = bf_ip * (hr_bf_pct / 100.0)
    bb_hbp_ip = bf_ip * ((bb_pct + hbp_pct) / 100.0)
    k_ip = bf_ip * (k_pct / 100.0)
    return 13.0 * hr_ip + 3.0 * bb_hbp_ip - 2.0 * k_ip + c_fip


def validate_sql_store(records: Dict[str, Dict[str, Any]]) -> str:
    engine_name = "DuckDB" if HAS_DUCKDB else "SQLite3"
    con = duckdb.connect(":memory:") if HAS_DUCKDB else sqlite3.connect(":memory:")
    for stmt in [s.strip() for s in SCHEMA_SQL.split(";") if s.strip()]:
        con.execute(stmt)

    for key, r in records.items():
        con.execute(
            """
            INSERT INTO verified_player_season_registry VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                key, r["mlbamId"], r["fangraphsId"], r["name"], r["team"], r["season"],
                r["role"], r["pitches"], r["paOrTbf"], r["compBbe"], r["buntBbe"],
                r["avgEvComp"], r["kPct"], r["bbPct"], r["barrelPct"], r["hardHitPct"],
                r["batSpeed"], r["swingLength"], r["sprintSpeed"], r["canonicalFip"], r["wrcPlus"],
            ),
        )
    row_count = con.execute("SELECT COUNT(*) FROM verified_player_season_registry").fetchone()[0]
    assert row_count == 4, f"Expected 4 SQL-validated rows, got {row_count}"
    con.close()
    return engine_name


def evaluate_cohort_loocv(csv_path: Path) -> Dict[str, Any]:
    with csv_path.open("r", encoding="utf-8") as f:
        cohort: List[Dict[str, Any]] = list(csv.DictReader(f))
    assert len(cohort) >= 50, f"Cohort minimum N>=50 violated: N={len(cohort)}"

    for c in cohort:
        for k in list(c.keys()):
            if k not in ("pitcher_id", "name", "team_transition", "seasons", "transition_type"):
                c[k] = float(c[k])

    n = len(cohort)
    s_fips = np.array([
        compute_canonical_fip(
            c["starter_k_pct"], c["starter_bb_pct"], c["starter_hbp_pct"],
            c["starter_hr_bf_pct"], c["starter_bf_ip"], c["c_fip"]
        )
        for c in cohort
    ])
    r_fips = np.array([
        compute_canonical_fip(
            c["reliever_k_pct"], c["reliever_bb_pct"], c["reliever_hbp_pct"],
            c["reliever_hr_bf_pct"], c["reliever_bf_ip"], c["c_fip"]
        )
        for c in cohort
    ])
    weights = np.array([
        (2.0 * c["starter_tbf"] * c["reliever_tbf"]) / (c["starter_tbf"] + c["reliever_tbf"])
        for c in cohort
    ])

    X = np.array([
        [
            math.log(c["starter_pitches_app"] / c["reliever_pitches_app"]),
            math.log(c["starter_pitches_app"] / c["reliever_pitches_app"]) * (c["starter_k_pct"] - 24.0),
            math.log(c["starter_pitches_app"] / c["reliever_pitches_app"]) * (c["starter_bb_pct"] - 9.5),
            math.log(c["starter_pitches_app"] / c["reliever_pitches_app"]) * (c["starter_hr_bf_pct"] - 2.8),
        ]
        for c in cohort
    ])
    Y = np.array([
        [
            c["reliever_k_pct"] - c["starter_k_pct"],
            c["reliever_bb_pct"] - c["starter_bb_pct"],
            c["reliever_hr_bf_pct"] - c["starter_hr_bf_pct"],
            c["reliever_bf_ip"] - c["starter_bf_ip"],
            c["reliever_velo"] - c["starter_velo"],
        ]
        for c in cohort
    ])

    def fit_ridge(Xm: np.ndarray, Ym: np.ndarray, wm: np.ndarray, lam: float) -> np.ndarray:
        W = np.diag(wm / np.sum(wm) * len(wm))
        P = np.diag([0.0, lam, lam, lam])
        return np.linalg.solve(Xm.T @ W @ Xm + P, Xm.T @ W @ Ym)

    def loocv_rmse(lam: float) -> float:
        sq = 0.0
        for i in range(n):
            mask = np.arange(n) != i
            B = fit_ridge(X[mask], Y[mask], weights[mask], lam)
            d = X[i] @ B
            c = cohort[i]
            pfip = compute_canonical_fip(
                max(5.0, min(60.0, c["starter_k_pct"] + float(d[0]))),
                max(1.0, min(25.0, c["starter_bb_pct"] + float(d[1]))),
                c["starter_hbp_pct"],
                max(0.0, min(10.0, c["starter_hr_bf_pct"] + float(d[2]))),
                max(3.6, min(5.0, c["starter_bf_ip"] + float(d[3]))),
                c["c_fip"],
            )
            sq += (r_fips[i] - pfip) ** 2
        return math.sqrt(sq / n)

    rmse_zero = float(math.sqrt(np.mean((r_fips - s_fips) ** 2)))

    sq_mean = 0.0
    for i in range(n):
        mask = np.arange(n) != i
        wm = weights[mask] / np.sum(weights[mask])
        mean_delta = float(wm @ (r_fips[mask] - s_fips[mask]))
        sq_mean += (r_fips[i] - (s_fips[i] + mean_delta)) ** 2
    rmse_mean_shift = math.sqrt(sq_mean / n)

    rmse_ols = loocv_rmse(0.0)
    grid = [0.5, 1.0, 2.5, 5.0, 10.0, 15.0, 30.0]
    best_lam, best_rmse = min(((lam, loocv_rmse(lam)) for lam in grid), key=lambda t: t[1])

    selected = "RIDGE_RATE_ELASTICITY" if best_rmse < rmse_mean_shift else "HISTORICAL_MEAN_SHIFT"
    return {
        "cohortSize": n,
        "rmseZeroChange": round(rmse_zero, 4),
        "rmseHistoricalMeanShift": round(rmse_mean_shift, 4),
        "rmseUnregularizedOls": round(rmse_ols, 4),
        "rmseRidgeRegression": round(best_rmse, 4),
        "optimalLambda": best_lam,
        "selectedEstimator": selected,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync & verify MLB Player Dev Platform v3.1 data.")
    parser.add_argument("--verify", action="store_true", help="Run SQL + LOOCV verification and emit JSON")
    parser.add_argument("--cohort-csv", type=Path, default=Path("starter_to_reliever_cohort_60.csv"))
    parser.add_argument("--out-json", type=Path, default=Path("savant_registry_v3_1.json"))
    args = parser.parse_args()

    records = SNAPSHOT_2026_RECORDS
    for rec in records.values():
        if rec['role'] == 'PITCHER':
            observed = (13*rec['hr'] + 3*(rec['bb'] + rec['hbp']) - 2*rec['so']) / rec['ip'] + 3.102
            if round(observed, 2) != rec['canonicalFip']:
                raise ValueError(f"FIP from counts differs for {rec['name']}")
    sql_engine = validate_sql_store(records)

    # Canonical anchor string shared identically with TypeScript runtime digest check
    anchor_str = "|".join(
        f"{k}:{records[k]['mlbamId']}:{records[k]['pitches']}:{records[k]['paOrTbf']}:"
        f"{records[k]['kPct']:.1f}:{records[k]['bbPct']:.1f}:{records[k]['compBbe']}:{records[k]['avgEvComp']:.1f}"
        for k in ("scott", "slaten", "delauter", "bazzana")
    )
    sha256_hex = hashlib.sha256(anchor_str.encode("utf-8")).hexdigest()
    fnv1a_hex = fnv1a_32_hex(anchor_str)

    benchmark = evaluate_cohort_loocv(args.cohort_csv)

    artifact = {
        "schemaVersion": "3.1.0",
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sqlEngineValidated": sql_engine,
        "anchorString": anchor_str,
        "payloadSha256": sha256_hex,
        "payloadFnv1a32": fnv1a_hex,
        "conversionBenchmark": benchmark,
        "records": records,
    }
    args.out_json.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    print(f"[OK] SQL validation passed via {sql_engine} (4/4 player records).")
    print(f"[OK] Anchor FNV1a-32 = {fnv1a_hex} | SHA-256 = {sha256_hex[:16]}...")
    print(f"[OK] 60-Pitcher LOOCV Benchmark: {json.dumps(benchmark)}")


if __name__ == "__main__":
    main()

