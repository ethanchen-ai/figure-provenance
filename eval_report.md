# Skill Evaluation Summary Report

## 0. Overall Skill Score

- **Score**: **9.1 / 10.0** (Grade: **A**)
- **Evidence Level**: `E2`
- **Summary**: Production-ready: high reliability and clear measurable gain over baseline.
- **Provenance**: models=`gemini-3.5-flash-lite, gemini-4-hydrogen-tiered-xhigh` | harness=`antigravity` | skill_sha256=`e05b76ad96a3...`
- **Skill Context Payback**: ~1,011 tokens (`SKILL.md`) -> Median net savings **13,530 tokens/run** (**13.4x payback**)

| Dimension | Score | Evidence |
| :--- | :---: | :--- |
| Layer 1: Static & Security | 2.00 / 2.00 | 0 fails, 0 warns |
| Layer 2: Trigger Routing | 2.00 / 2.00 | F1=100.0% (P=100.0%, R=100.0%) |
| Layer 3a: Cross-Model Reliability (On) | 3.50 / 3.50 | avg Pass=100.0%, avg pass^k (p̂^k)=100.0% |
| Layer 3b: On-vs-Off Impact Gain | 1.59 / 2.50 | 6 A/B cell(s) evaluated |

Source: `results.csv`

## 1. Per-Condition Metrics (Median with Min-Max)

| Tier | Task | Cond | Pass (c/k) | pass@k | pass^k (p̂^k) | Total Tokens (Uncached+Out) | Output Tokens | Wall Time | Tool Calls | ETPS (Tokens/Success) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| flash_lite | T1 | Off | 0/3 (0%) | 0% | 0% | 67,104 (37,975-129,863) | 4,226 (2,224-5,146) | 37.0s (24.0s-73.0s) | 14 (11-36) | Inf (0 pass) |
| flash_lite | T1 | On | 3/3 (100%) | 100% | 100% | 46,044 (39,599-52,274) | 1,320 (1,062-1,779) | 29.0s (23.0s-31.0s) | 10 (7-21) | 45,972 |
| flash_lite | T2 | Off | 3/3 (100%) | 100% | 100% | 44,070 (40,033-46,120) | 1,334 (1,076-3,567) | 17.0s (15.0s-22.0s) | 7 (5-8) | 43,408 |
| flash_lite | T2 | On | 3/3 (100%) | 100% | 100% | 45,955 (43,078-49,239) | 1,655 (1,566-2,028) | 26.0s (22.0s-27.0s) | 10 (9-10) | 46,091 |
| flash_lite | T3 | Off | 3/3 (100%) | 100% | 100% | 65,864 (56,987-76,093) | 3,562 (2,951-5,784) | 38.0s (33.0s-45.0s) | 15 (10-20) | 66,315 |
| flash_lite | T3 | On | 3/3 (100%) | 100% | 100% | 41,883 (34,975-43,765) | 1,154 (1,013-1,312) | 18.0s (14.0s-20.0s) | 10 (9-10) | 40,208 |
| pro | T1 | Off | 3/3 (100%) | 100% | 100% | 143,224 (116,988-166,881) | 43,441 (35,535-52,533) | 239.0s (213.0s-292.0s) | 23 (21-29) | 142,364 |
| pro | T1 | On | 3/3 (100%) | 100% | 100% | 56,565 (55,356-57,114) | 8,538 (8,498-8,795) | 60.0s (55.0s-69.0s) | 11 (11-12) | 56,345 |
| pro | T2 | Off | 3/3 (100%) | 100% | 100% | 63,285 (48,244-64,861) | 8,006 (7,735-8,722) | 52.0s (47.0s-52.0s) | 8 (8-12) | 58,797 |
| pro | T2 | On | 3/3 (100%) | 100% | 100% | 62,721 (61,341-65,198) | 8,289 (6,372-8,388) | 61.0s (60.0s-62.0s) | 14 (13-16) | 63,087 |
| pro | T3 | Off | 3/3 (100%) | 100% | 100% | 61,570 (61,147-65,019) | 13,902 (13,076-14,315) | 87.0s (72.0s-89.0s) | 8 (7-10) | 62,579 |
| pro | T3 | On | 3/3 (100%) | 100% | 100% | 55,570 (51,484-59,644) | 6,704 (5,815-7,523) | 52.0s (49.0s-58.0s) | 9 (8-10) | 55,566 |

_Note: `pass^k (p̂^k)` uses the plug-in estimator `(c/k)^k` (e.g., 2/3 -> 30%), unlike τ-bench's combinatorial `C(c,k)/C(n,k)`._

## 2. On vs. Off Token-ROI & Quota Impact

| Tier | Task | Pass Rate (Off -> On) | Hake Gain (g) | Total Tokens Delta | Pass-Only Tokens Delta | Output Tokens Delta | ETPS Delta | Quota Stretch | Wall Time Delta | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| flash_lite | T1 | 0% -> 100% | +100.0% | -31.4% | N/A | -68.8% | N/A | Unlocked (0->Pass) | -21.6% | Reliability lift (Off had retry waste; Pass-Only & ETPS show true quota savings) |
| flash_lite | T2 | 100% -> 100% | N/A | +4.3% | +4.3% | +24.1% | +6.2% | 0.9x | +52.9% | Regression-Only Cell (100% -> 100%) |
| flash_lite | T3 | 100% -> 100% | N/A | -36.4% | -36.4% | -67.6% | -39.4% | 1.6x | -52.6% | Regression-Only Cell (100% -> 100%) |
| pro | T1 | 100% -> 100% | N/A | -60.5% | -60.5% | -80.3% | -60.4% | 2.5x | -74.9% | Regression-Only Cell (100% -> 100%) |
| pro | T2 | 100% -> 100% | N/A | -0.9% | -0.9% | +3.5% | +7.3% | 0.9x | +17.3% | Regression-Only Cell (100% -> 100%) |
| pro | T3 | 100% -> 100% | N/A | -9.7% | -9.7% | -51.8% | -11.2% | 1.1x | -40.2% | Regression-Only Cell (100% -> 100%) |

### Paired Difference Summary (Miller, 2024 — n=6 cells, 95% t-CI)

| Metric (On - Off) | Mean Delta | 95% CI |
| :--- | :---: | :---: |
| Pass Rate (pp) | +16.7 pp | [-26.2, +59.5] pp |
| Tokens/Run (Pass-Only fallback Total) | -22,730 | [-57,441, +11,982] |
| Wall Time (s) | -37.3s | [-112.3s, +37.7s] |

## 2b. Model Downgrade Savings (Higher-Tier Off -> Lower-Tier On)

| Task | Model Shift (Off -> On) | Pass Rate Parity | Speedup | ETPS Token Delta | Output Token Savings | Token Stretch |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| T1 | `pro` Off -> `flash_lite` On | 100% -> 100% | 8.2x | -67.7% | -97.0% | 3.1x |
| T2 | `pro` Off -> `flash_lite` On | 100% -> 100% | 2.0x | -21.6% | -79.3% | 1.3x |
| T3 | `pro` Off -> `flash_lite` On | 100% -> 100% | 4.8x | -35.7% | -91.7% | 1.6x |
