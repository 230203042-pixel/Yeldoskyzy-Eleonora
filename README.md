# FoodMaster (Lactalis Kazakhstan): where does the raw milk get stuck?

**Author:** Yeldoskyzy Eleonora · **Course:** Data Analytics, Project 2, Task 2

A bottleneck case for a real Kazakh company, built from public information.
**Short version:** read `memo.pdf` (1 page). **How the data was made:** `data_note.pdf` (1 page).

> The delivery log in this repo is **simulated**, anchored to real public figures (listed below).
> It is not FoodMaster data, and the results show the method and its logic, not FoodMaster's actual numbers.

## 1. Problem
In 2025 FoodMaster sold 445 thousand tonnes of dairy in milk equivalent, **23.4% less than in 2024**, while Milkh (+14.5%) and
Danone Berkut (+14.4%) grew (S1). In August 2026 the company set aside **8.2 bn KZT for plant modernisation** (S2).
Before spending it, the company needs to know where the process is actually stuck.

## 2. Public evidence
| ID | Source | What it shows |
|---|---|---|
| S1 | DairyNews, AqAltyn 2026 congress (Dec 2026) | FoodMaster −23.4% in 2025 while competitors grew |
| S2 | DairyNews (Aug 2026) | 8.2 bn KZT for modernisation |
| S3 | DairyNews / Kursiv (Sep 2025) | Plants in Yesik, Shymkent, Pavlodar; revenue 84.3 bn KZT (2024) |
| S4 | DairyNews, M. Mishchenko (2026) | Plant loading depends on the raw-milk base; some regions chronically short |
| S5 | DairyNews, K. Islamov (2026) | Processing at 77% utilisation; chronic raw-milk shortage, esp. north and east |
| S6 | Informburo | 73% of milk comes from household plots; 80% of it fails safety requirements |
| S7 | FAO | More than half of milk collected for industry comes from smallholders |
| S8 | DairyNews / Kursiv (Jan 2026) | Raw milk about 220 KZT/l |
| S9 | stat.gov.kz, monthly bulletins 2025 | **Real data:** monthly cow-milk output (seasonality) |

Full URLs, dates and the exact fact used: `sources.csv`. Together they show the shortage of usable raw milk is real and industry-wide.
They do not show how much milk FoodMaster itself rejects; that is what the simulated log stands in for.

## 3. Process and bottleneck
**Cow → household plot or farm → collection point (cooling) → truck → 🔴 PLANT GATE: lab test, accept or reject → processing → packing → shops**

The red step is the bottleneck.
Plants run at about 77% of capacity (S5), so the plant itself is not the slowest step. Everything after the gate can only use milk
that passed it. Four possible reasons the gate is short (`study_plan.md`): **(1) household milk is rejected for quality**,
**(2) less milk arrives in winter**, (3) competitors pay more, (4) plant downtime. Reasons 1 and 2 are tested.

## 4. Dataset and cleaning
- 6,101 simulated deliveries to 3 plants, 1 Jan – 31 Dec 2025, seed 20261212 (`generate_data.py`).
- Deliveries per month follow the **real** 2025 monthly milk output from stat.gov.kz (`real_milk_monthly_2025.csv`).
- `data_raw.csv`: 6,161 rows × 15 columns, made messy on purpose: 60 duplicate rows, 3 date formats, Russian/English labels,
  decimal commas, 40 temperatures in °F, 43 missing/negative/impossible volumes, 40 missing somatic counts, да/нет labels.
- `data_clean.csv`: **6,058 rows × 19 columns** (4 derived). Every step with row counts and the reason: `cleaning_audit.csv`.
- Column meaning, type, unit, range and missing code: `data_dictionary.csv`.
- Column types: 10 numeric, 4 categorical, 1 date, target `accepted` (Test A uses `rejected` = 1 − accepted).
- No personal data: suppliers are codes (CP-0001, FM-0001).

## 5. Hypotheses and results (two-sided, α = 0.05, both hold after Holm correction)
| Test | H0 | Result | Decision |
|---|---|---|---|
| **A** chi-square | Household and farm deliveries are rejected at the same rate | Household **33.7%** vs farm **4.2%**: +29.5 pp (95% CI 27.8–31.3), χ² = 794.7, p < 1e-170 | **H0 rejected** |
| **B** Welch t-test | Accepted litres per plant-day are the same in winter and summer | Winter **16,130 l** vs summer **28,229 l**: −12,100 l (−43%; 95% CI −14,071 to −10,129), t = −12.05, p = 2e-30 | **H0 rejected** |

What else the notebook shows:
- **Household milk is 78% of all rejected litres**, even though it is only 31% of litres offered. 42% of all rejected litres are household milk in summer.
- The most common failed check for rejected household milk is **temperature above 10 °C (45%)**, then bacteria (23%) and somatic cells (19%).
- **Seed check:** with 20 other random seeds the household rejection rate stays at 31.5–35.4%, and both H0s are rejected every time.
- **What-if — 3 °C colder household milk** (better cooling at collection points): household rejection falls from 33% to 22% and about
  +1.0 mln litres a year pass the gate (+4%) in the simulated sample.
- **Stricter premium rule** (somatic ≤ 400k, bacteria ≤ 100k): 94% of household deliveries would fail. Tighter standards without
  better supply would make the gate much worse.
- Test B holds at each plant separately (Yesik, Shymkent, Pavlodar).

![results](results.png)

## 6. Recommendation (Goldratt's 5 steps)
1. **Identify:** confirm with FoodMaster's real gate lab log: run `analysis.ipynb` on it (same columns). Use the rejection rate by supplier type and month as the KPI.
2. **Exploit (no big spending):** test household milk at the collection point, not at the plant; pay a bonus for milk under 10 °C;
   send summer routes to the farthest collection points first, before the milk warms up.
3. **Subordinate:** plan production (yogurt, cheese, butter) to the milk that passes the gate in each season, not to plant capacity.
   In winter, give priority to products that use less fresh milk.
4. **Elevate:** spend part of the 8.2 bn KZT on coolers at collection points and on contracts with organised farms
   (rejection 4%) for winter volume, before buying more processing capacity.
5. **Repeat:** when household rejection falls, check the next constraint: competitor prices (reason 3).

**Proof the fix works:** a pilot (not run): give cooling and quality bonuses to a random half of collection points for 3 months,
then test H0: "rejection rate is the same at pilot and control points".

## 7. Bias and limits
The delivery log is simulated, so the effect sizes come from assumptions anchored to public figures, not from FoodMaster's records.
Only 2025 is covered, so one unusual year can shape the seasonal pattern. National milk output stands in for the plants' own regions.
Price competition (reason 3) and plant downtime (reason 4) are not modelled. Don't use these numbers for supplier contracts, budgets
or judging any real supplier. More detail: `data_note.pdf`.

## 8. Files and how to reproduce
| File | What it is |
|---|---|
| `memo.pdf` | 1-page memo: problem → bottleneck → H1 → H0 → result → advice |
| `data_note.pdf` | 1-page data note: sources, contents, gaps, what not to use it for |
| `study_plan.md` | Hypotheses, tests and assumptions, fixed before running the tests |
| `sources.csv` | Every public source: URL, date, fact used |
| `real_milk_monthly_2025.csv` | Real stat.gov.kz monthly milk output 2025, URL per month, accessed 2026-12-12 |
| `generate_data.py` | Simulation (seed 20261212) → `data_raw.csv` |
| `data_raw.csv` / `data_clean.csv` | Raw and clean data |
| `analysis.ipynb` | Cleaning, data dictionary, tests, sensitivity, chart |
| `cleaning_audit.csv`, `data_dictionary.csv`, `test_results.csv`, `sensitivity.csv`, `results.png` | Notebook outputs |

**To reproduce:** install the packages in `requirements.txt`, then open `analysis.ipynb` and run all cells.
Running `generate_data.py` first is optional: it rebuilds `data_raw.csv`, and the same seed always gives the same file.
