# Study plan (written before running the tests)

## Business question
FoodMaster's 2025 sales fell 23.4% in milk equivalent while its two nearest competitors grew about 14% (S1).
A dairy plant can only make as much product as the raw milk it accepts at the gate. So the question is:
**at the plant gate, is milk lost because too little arrives (seasonal supply) or because too much is rejected (quality of household-plot milk)?**

## Process map
Cow → household plot / farm → collection point (cooling) → truck → **plant gate: lab test → accept / reject** → processing → packing → retail

The gate is the bottleneck candidate: everything after it can only run on milk that passed it.

## Possible reasons the gate is short of milk (do not overlap, cover the gate)
1. **Quality:** household-plot milk fails the gate test more often (temperature, bacteria, somatic cells, antibiotics). ← tested first (Test A)
2. **Season:** cows give much less milk in winter, so less arrives. ← tested second (Test B)
3. **Price:** competitors pay more per litre, so suppliers switch. Not tested: no public price-by-buyer data.
4. **Plant side:** downtime or capacity limits inside the plant. Not tested: plants run at about 77% (S5), so capacity is not the first suspect.

## Hypotheses (two-sided, α = 0.05, Holm correction for 2 tests)
| | H0 (tested) | H1 | Column | Test |
|---|---|---|---|---|
| A | The rejection rate is the same for household and farm deliveries | The rates differ | `rejected` by `supplier_type` | Pearson chi-square, 2×2 |
| B | Mean accepted litres per plant per day is the same in winter (Nov–Feb) and summer (May–Aug) | The means differ | `accepted_litres` summed per plant-day, by `season` | Welch t-test |

Rows with `supplier_type = unknown` are left out of Test A only. Plant-days with no delivery count as 0 in Test B.
Spring/autumn ("shoulder") months are left out of Test B only, so the two seasons are clearly apart.

## Simulation assumptions (anchors in `sources.csv`)
- Seed 20261212. Period 1 Jan – 31 Dec 2025. 3 plants: Yesik 7.4, Shymkent 4.9, Pavlodar 4.1 sampled deliveries/day on average.
- Daily deliveries ~ Poisson(plant rate × month index); **month index = real 2025 monthly milk output ÷ its mean (S9)**.
- 55% of deliveries come from household plots via collection points (S7: "more than half").
- Volume: household lognormal, median 2,400 l; farm lognormal, median 6,800 l.
- Gate temperature: household N(5.6, 2.0) °C, farm N(5.0, 1.4) °C, + 0.012 °C per km, + 1.2 °C in May–Aug.
- Bacteria (thousand CFU/ml): household lognormal median 180, farm 70, ×1.35 in summer. Somatic cells: household median 380k, farm 280k.
- Fat / protein: household N(3.50, 0.35) / N(3.08, 0.15); farm N(3.65, 0.22) / N(3.15, 0.12).
- Antibiotics positive: household 3%, farm 0.8%.
- Price: 220 KZT/l base (S8), +12 in winter, −10 in summer, −8 household, +6 farm, noise sd 4.
- **Acceptance rule (assumed):** temp ≤ 10 °C, somatic ≤ 750k/ml, bacteria ≤ 500k CFU/ml, fat and protein ≥ 2.8%, antibiotics negative.
  It is modelled on EAEU TR CU 033/2013 raw-milk limits; check the exact limits before any real use. 2% of lab decisions are flipped (noise).
- **Calibration (an assumption, not a measurement):** the quality distributions were set so that roughly 30% of household and 5% of farm
  deliveries fail the rule. S6 says 80% of household milk fails safety requirements nationally, but collection points pre-screen and cool
  milk before it reaches the plant, so a lower gate rate is assumed. Because of this, the *size* of the Test A gap comes from the assumption;
  the notebook shows how to measure it once real lab logs are available.

## What would change the conclusion
- If the rejection gap stays under 5 percentage points with real lab data → quality is not the bottleneck; go to reason 3 (price).
- If winter and summer intake differ by less than 10% → season is not the bottleneck.

## Rules I follow
No change of hypotheses after seeing results. Both tests are reported whatever the p-value. Wording: "H0 rejected / not rejected", never "proved".
