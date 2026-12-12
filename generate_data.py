"""
generate_data.py - builds data_raw.csv for the FoodMaster raw-milk intake case.

The deliveries are SIMULATED. They are anchored to real public numbers:
  * monthly cow-milk output in Kazakhstan, 2025 (stat.gov.kz, real_milk_monthly_2025.csv)
    -> sets how many deliveries arrive each month (seasonality)
  * raw-milk purchase price of about 220 KZT/l (Government estimate, Kursiv / DairyNews, Jan 2026)
  * more than half of milk collected for industry comes from smallholders (FAO)
  * FoodMaster plants: Yesik (Almaty region), Shymkent, Pavlodar (Kursiv / DairyNews, 2025)
Everything else (quality distributions, volumes, distances) is an assumption,
listed in study_plan.md and data_note.pdf.

Run:  python generate_data.py          -> writes data_raw.csv (seed 20261212)
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 20261212
HERE = Path(__file__).resolve().parent

# Plant acceptance rule (modelled on EAEU TR CU 033/2013 raw-milk limits; see study_plan.md)
RULE = dict(max_temp_c=10.0, max_somatic_k=750, max_bacteria_k=500,
            min_fat_pct=2.8, min_protein_pct=2.8)

PLANTS = {"Yesik": 7.4, "Shymkent": 4.9, "Pavlodar": 4.1}   # mean deliveries/day sampled
HOUSEHOLD_SHARE = 0.55                                       # FAO: > half of collected milk


def season_index():
    real = pd.read_csv(HERE / "real_milk_monthly_2025.csv")
    idx = real["monthly_milk_kt"] / real["monthly_milk_kt"].mean()
    return dict(zip(range(1, 13), idx.round(4)))


def accept_by_rule(df, rule=RULE):
    ok = ((df["temp_c"] <= rule["max_temp_c"]) &
          (df["somatic_cells_k"] <= rule["max_somatic_k"]) &
          (df["bacteria_k"] <= rule["max_bacteria_k"]) &
          (df["fat_pct"] >= rule["min_fat_pct"]) &
          (df["protein_pct"] >= rule["min_protein_pct"]) &
          (df["antibiotic_test"] == "negative"))
    return ok.astype(int)


def simulate(seed=SEED):
    """Return a CLEAN simulated delivery table (before dirt is added)."""
    rng = np.random.default_rng(seed)
    sidx = season_index()
    days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    rows = []
    for d in days:
        s = sidx[d.month]
        for plant, lam in PLANTS.items():
            n = rng.poisson(lam * s)
            for _ in range(n):
                hh = rng.random() < HOUSEHOLD_SHARE
                rows.append((d, plant, "household" if hh else "farm"))
    df = pd.DataFrame(rows, columns=["date", "plant", "supplier_type"])
    n = len(df)
    hh = (df["supplier_type"] == "household").to_numpy()
    m = df["date"].dt.month.to_numpy()
    summer = np.isin(m, [5, 6, 7, 8])
    winter = np.isin(m, [11, 12, 1, 2])

    df["supplier_id"] = np.where(hh, [f"CP-{i:04d}" for i in rng.integers(1, 261, n)],
                                     [f"FM-{i:04d}" for i in rng.integers(1, 121, n)])
    df["distance_km"] = np.where(hh, rng.uniform(30, 250, n), rng.uniform(15, 120, n)).round(0)
    df["litres"] = np.where(hh, rng.lognormal(np.log(2400), 0.35, n),
                                rng.lognormal(np.log(6800), 0.30, n)).round(0)
    # temperature at the gate: household milk travels longer, often without cooling
    df["temp_c"] = (np.where(hh, rng.normal(5.6, 2.0, n), rng.normal(5.0, 1.4, n))
                    + 0.012 * df["distance_km"] + np.where(summer, 1.2, 0)).round(1)
    df["fat_pct"] = np.where(hh, rng.normal(3.50, 0.35, n), rng.normal(3.65, 0.22, n)).round(2)
    df["protein_pct"] = np.where(hh, rng.normal(3.08, 0.15, n), rng.normal(3.15, 0.12, n)).round(2)
    df["somatic_cells_k"] = np.where(hh, rng.lognormal(np.log(380), 0.45, n),
                                         rng.lognormal(np.log(280), 0.35, n)).round(0)
    df["bacteria_k"] = (np.where(hh, rng.lognormal(np.log(180), 0.6, n),
                                     rng.lognormal(np.log(70), 0.5, n))
                        * np.where(summer, 1.35, 1.0)).round(0)
    df["antibiotic_test"] = np.where(rng.random(n) < np.where(hh, 0.03, 0.008),
                                     "positive", "negative")
    base_price = 220 + np.where(winter, 12, 0) + np.where(summer, -10, 0)
    df["price_kzt_per_l"] = (base_price + np.where(hh, -8, 6) + rng.normal(0, 4, n)).round(1)

    acc = accept_by_rule(df).to_numpy()
    flip = rng.random(n) < 0.02                       # 2% lab noise / manual override
    df["accepted"] = np.where(flip, 1 - acc, acc)

    df = df.sort_values(["date", "plant"]).reset_index(drop=True)
    df.insert(0, "delivery_id", [f"D{i:05d}" for i in range(1, len(df) + 1)])
    cols = ["delivery_id", "date", "plant", "supplier_id", "supplier_type", "distance_km",
            "litres", "temp_c", "fat_pct", "protein_pct", "somatic_cells_k", "bacteria_k",
            "antibiotic_test", "price_kzt_per_l", "accepted"]
    return df[cols]


def add_dirt(df, seed=SEED):
    """Make the file look like a real export: mixed formats, typos, gaps, duplicates."""
    rng = np.random.default_rng(seed + 1)
    raw = df.copy().astype(object)
    n = len(raw)
    # dates in three formats
    d = pd.to_datetime(df["date"])
    fmt = rng.choice(3, n, p=[0.7, 0.2, 0.1])
    raw["date"] = np.select([fmt == 0, fmt == 1],
                            [d.dt.strftime("%Y-%m-%d"), d.dt.strftime("%d.%m.%Y")],
                            d.dt.strftime("%Y/%m/%d"))
    # plant spellings
    variants = {"Yesik": ["Yesik", "Есик", "ESIK ", "yesik"],
                "Shymkent": ["Shymkent", "Шымкент", "shymkent"],
                "Pavlodar": ["Pavlodar", "Павлодар", "PAVLODAR"]}
    raw["plant"] = [rng.choice(variants[p], p=None) if rng.random() < 0.25 else p
                    for p in df["plant"]]
    # supplier type labels
    st = {"household": ["household", "ЛПХ", "Household"], "farm": ["farm", "Ферма", "FARM"]}
    raw["supplier_type"] = [rng.choice(st[s]) if rng.random() < 0.25 else s
                            for s in df["supplier_type"]]
    raw.loc[rng.choice(n, 15, replace=False), "supplier_type"] = ""
    # comma decimals for fat
    i = rng.choice(n, int(n * 0.15), replace=False)
    raw.loc[i, "fat_pct"] = [str(v).replace(".", ",") for v in df.loc[i, "fat_pct"]]
    # some gate temperatures typed in Fahrenheit
    i = rng.choice(n, 40, replace=False)
    raw.loc[i, "temp_c"] = (df.loc[i, "temp_c"] * 9 / 5 + 32).round(1)
    # litres: missing, negative, impossible
    i = rng.choice(n, 30, replace=False); raw.loc[i, "litres"] = rng.choice(["", "н/д"], 30)
    i = rng.choice(n, 8, replace=False);  raw.loc[i, "litres"] = -df.loc[i, "litres"]
    i = rng.choice(n, 5, replace=False);  raw.loc[i, "litres"] = 99999
    # somatic cells missing
    i = rng.choice(n, 40, replace=False); raw.loc[i, "somatic_cells_k"] = ""
    # accepted label variants
    lab = {1: ["1", "да", "yes"], 0: ["0", "нет", "no"]}
    raw["accepted"] = [rng.choice(lab[int(a)]) if rng.random() < 0.2 else str(int(a))
                       for a in df["accepted"]]
    # 60 exact duplicate rows (double export)
    dup = raw.loc[rng.choice(n, 60, replace=False)]
    raw = pd.concat([raw, dup]).sample(frac=1, random_state=seed).reset_index(drop=True)
    return raw


if __name__ == "__main__":
    clean_truth = simulate()
    raw = add_dirt(clean_truth)
    raw.to_csv(HERE / "data_raw.csv", index=False)
    print(f"data_raw.csv: {len(raw)} rows, {raw.shape[1]} columns")
    print(clean_truth.groupby("supplier_type")["accepted"].mean().round(3))
