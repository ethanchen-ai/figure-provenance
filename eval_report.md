# Skill Evaluation Summary Report

## 0. Overall Skill Score

- **Score**: **7.8 / 10.0** (Grade: **C**)
- **Evidence Level**: `E2`
- **Summary**: Pass-rate regression detected with Skill On and no net reliability lift; revise or rollback before use.
- **Provenance**: models=`gemini-3.5-flash-lite, gemini-4-hydrogen-tiered-xhigh` | harness=`antigravity` | skill_sha256=`e05b76ad96a3...`
- **Skill Context Payback**: ~1,011 tokens (`SKILL.md`) -> Median net savings **14,242 tokens/run** (**14.1x payback**)

| Dimension | Score | Evidence |
| :--- | :---: | :--- |
| Layer 1: Static & Security | 2.00 / 2.00 | 0 fails, 0 warns |
| Layer 2: Trigger Routing | 2.00 / 2.00 | F1=100.0% (P=100.0%, R=100.0%) |
| Layer 3a: Cross-Model Reliability (On) | 2.75 / 3.50 | avg Pass=83.3%, avg pass^k (p̂^k)=72.2% |
| Layer 3b: On-vs-Off Impact Gain | 1.02 / 2.50 | 6 A/B cell(s) evaluated |

Source: `results.csv`

## 1. Per-Condition Metrics (Median with Min-Max)

| Tier | Task | Cond | Pass (c/k) | pass@k | pass^k (p̂^k) | Total Tokens (Uncached+Out) | Output Tokens | Wall Time | Tool Calls | ETPS (Tokens/Success) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| flash_lite | T1 | Off | 3/3 (100%) | 100% | 100% | 119,282 (100,368-125,704) | 9,811 (3,290-12,442) | 79.0s (62.0s-93.0s) | 28 (20-31) | 115,118 |
| flash_lite | T1 | On | 2/3 (67%) | 100% | 30% | 46,309 (38,480-75,877) | 2,055 (1,332-3,329) | 28.0s (17.0s-51.0s) | 11 (9-19) | 80,333 |
| flash_lite | T2 | Off | 3/3 (100%) | 100% | 100% | 53,662 (43,620-54,967) | 2,882 (1,744-3,048) | 30.0s (17.0s-77.0s) | 9 (5-12) | 50,750 |
| flash_lite | T2 | On | 1/3 (33%) | 100% | 4% | 34,682 (34,558-69,342) | 852 (812-2,433) | 10.0s (9.0s-91.0s) | 6 (6-19) | 138,582 |
| flash_lite | T3 | Off | 3/3 (100%) | 100% | 100% | 57,900 (56,074-72,584) | 5,038 (2,384-7,244) | 36.0s (33.0s-55.0s) | 13 (11-16) | 62,186 |
| flash_lite | T3 | On | 3/3 (100%) | 100% | 100% | 48,521 (36,119-55,884) | 1,105 (982-2,019) | 31.0s (21.0s-184.0s) | 9 (6-11) | 46,841 |
| pro | T1 | Off | 3/3 (100%) | 100% | 100% | 104,572 (96,650-111,229) | 30,197 (26,331-31,164) | 176.0s (175.0s-184.0s) | 19 (18-20) | 104,150 |
| pro | T1 | On | 3/3 (100%) | 100% | 100% | 61,850 (60,884-63,027) | 9,552 (8,489-9,758) | 70.0s (65.0s-74.0s) | 11 (11-12) | 61,920 |
| pro | T2 | Off | 3/3 (100%) | 100% | 100% | 50,779 (48,042-55,476) | 7,252 (5,390-7,523) | 51.0s (42.0s-61.0s) | 7 (6-8) | 51,432 |
| pro | T2 | On | 3/3 (100%) | 100% | 100% | 61,927 (60,397-64,259) | 7,132 (7,057-7,850) | 68.0s (65.0s-73.0s) | 16 (13-17) | 62,194 |
| pro | T3 | Off | 3/3 (100%) | 100% | 100% | 69,043 (56,545-71,522) | 14,425 (11,609-15,680) | 93.0s (71.0s-110.0s) | 8 (6-10) | 65,703 |
| pro | T3 | On | 3/3 (100%) | 100% | 100% | 60,702 (59,845-60,722) | 8,852 (8,432-8,882) | 71.0s (62.0s-73.0s) | 11 (9-11) | 60,423 |

_Note: `pass^k (p̂^k)` uses the plug-in estimator `(c/k)^k` (e.g., 2/3 -> 30%), unlike τ-bench's combinatorial `C(c,k)/C(n,k)`._

## 2. On vs. Off Token-ROI & Quota Impact

| Tier | Task | Pass Rate (Off -> On) | Hake Gain (g) | Total Tokens Delta | Pass-Only Tokens Delta | Output Tokens Delta | ETPS Delta | Quota Stretch | Wall Time Delta | Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| flash_lite | T1 | 100% -> 67% | -33% | -61.2% | -48.8% | -79.1% | -30.2% | 1.4x | -64.6% | Pass Rate regressed |
| flash_lite | T2 | 100% -> 33% | -67% | -35.4% | -35.6% | -70.4% | +173.1% | 0.4x | -66.7% | Pass Rate regressed |
| flash_lite | T3 | 100% -> 100% | N/A | -16.2% | -16.2% | -78.1% | -24.7% | 1.3x | -13.9% | Regression-Only Cell (100% -> 100%) |
| pro | T1 | 100% -> 100% | N/A | -40.9% | -40.9% | -68.4% | -40.5% | 1.7x | -60.2% | Regression-Only Cell (100% -> 100%) |
| pro | T2 | 100% -> 100% | N/A | +22.0% | +22.0% | -1.7% | +20.9% | 0.8x | +33.3% | Regression-Only Cell (100% -> 100%) |
| pro | T3 | 100% -> 100% | N/A | -12.1% | -12.1% | -38.6% | -8.0% | 1.1x | -23.7% | Regression-Only Cell (100% -> 100%) |

### Paired Difference Summary (Miller, 2024 — n=6 cells, 95% t-CI)

| Metric (On - Off) | Mean Delta | 95% CI |
| :--- | :---: | :---: |
| Pass Rate (pp) | -16.7 pp | [-45.9, +12.6] pp |
| Tokens/Run (Pass-Only fallback Total) | -21,098 | [-47,598, +5,402] |
| Wall Time (s) | -29.2s | [-73.4s, +14.9s] |

## 2b. Model Downgrade Savings (Higher-Tier Off -> Lower-Tier On)

| Task | Model Shift (Off -> On) | Pass Rate Parity | Speedup | ETPS Token Delta | Output Token Savings | Token Stretch |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| T3 | `pro` Off -> `flash_lite` On | 100% -> 100% | 3.0x | -28.7% | -92.3% | 1.4x |

### Diagnostic Notes

- [WARN] `flash_lite/T1` Pass Rate regressed with Skill On (100% -> 67%).
- [WARN] `flash_lite/T1` has small sample size (k=3) with partial pass rate; increase to k=5-10 for statistical power.
- [WARN] `flash_lite/T2` Pass Rate regressed with Skill On (100% -> 33%).
- [WARN] `flash_lite/T2` has small sample size (k=3) with partial pass rate; increase to k=5-10 for statistical power.
