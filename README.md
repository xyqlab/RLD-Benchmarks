# RLD Benchmarks

We compare **relay-list decoding (RLD)** with Relay-BP in simulated quantum memory experiments on the Kasai and BB144 codes. The BB144 benchmark also includes BP+LSD. This repository contains the failure counts, timing measurements, and Python scripts needed to verify the tables and regenerate the figures.

[Experimental protocol](PROTOCOL.md) · [Verify the results](#verify-the-results) · [Error rates](data/accuracy.csv) · [Single-shot latency](data/single_summary.csv) · [Mean time per shot](data/timing.csv) · [Ratios](data/ratios.csv)

## RLD results at a glance

One shot covers all rounds of error correction for one code block. We report the logical error rate (LER) **per logical qubit per round** and decoding time **per complete shot**.

| Benchmark | Physical error rate | Block failures / shots | Estimated LER | 95% confidence interval |
|---|---:|---:|---:|---:|
| Kasai ⟦1152,580⟧, 8 rounds | 1.50% | 10 / 4,000,000 | 5.39 × 10⁻¹⁰ | 1.49 × 10⁻¹⁰ to 1.37 × 10⁻⁹ |
| BB ⟦144,12,12⟧, 12 rounds | 0.10% | 2 / 212,040,000 | 6.55 × 10⁻¹¹ | 7.93 × 10⁻¹² to 2.37 × 10⁻¹⁰ |

All ratios below divide the baseline value by the corresponding RLD value. We calculate ratios before rounding. Timing comparisons apply to the hardware and batch sizes shown.

## Kasai ⟦1152,580⟧

### Single-shot latency and logical error rate

Each decoder processed a full block of 580 logical qubits over eight rounds under phenomenological noise at *p* = 1.50%. Relay-BP had **4.40×** the estimated LER and **16.05×** the median single-shot latency of RLD.

| Decoder | Block failures / shots | Estimated LER | Timing hardware | Timed shots | Median | P99 |
|---|---:|---:|---|---:|---:|---:|
| RLD | 10 / 4,000,000 | 5.39 × 10⁻¹⁰ | RTX 3090 | 2,000 | **2.58 ms** | 6.93 ms |
| Relay-BP | 11 / 1,000,000 | 2.37 × 10⁻⁹ | Xeon Gold 6330, single thread | 500 | 41.45 ms | 100.67 ms |

![Cumulative distributions of single-shot latency on Kasai. Median latency was 2.58 ms for RLD and 41.45 ms for Relay-BP. The time axis is logarithmic.](figures/kasai.svg)

We measured latency in separate runs with a batch size of one. None of the 2,000 timed RLD shots triggered a deeper search. In the accuracy runs, 735 of 4,000,000 shots did. The latency sample therefore cannot establish a worst-case bound or show whether a decoder would meet a device's feedback deadline.

### Batched decoding and published comparisons

The results below use the same code, round count, and noise parameters. Hardware, batch sizes, and timing methods vary across studies.

| Decoder | Hardware | Batch size | Mean ms/shot | Estimated LER | Timing source |
|---|---|---:|---:|---:|---|
| RLD | RTX 3090 | 128 | **2.283** | 5.39 × 10⁻¹⁰ | 3 runs of 2,048 shots each |
| RLD | RTX 3090 | 64 | 2.360 | Same accuracy runs | 1,024 shots in a separate run |
| Neural Triage | NVIDIA H-series | 64 | 4.227 | 1.84 × 10⁻¹⁰ | [Hu et al., Table I](https://arxiv.org/pdf/2610.40490v2#page=4), estimate |
| Neural Triage | NVIDIA H-series | 64 | 4.030 | — | [Hu et al., Table VI](https://arxiv.org/pdf/2610.40490v2#page=22), direct measurement |
| Tiered | CPU, 8 threads for COPT | 1 | 94.7 | 5.26 × 10⁻¹⁰ | [Hu et al., Table I](https://arxiv.org/pdf/2610.40490v2#page=4), estimate |

The choice of batch size and timing method affects the comparison.

- **Published estimates.** With RLD at batch size 128 as the reference, the Table I estimates give time ratios of **1.85×** for Neural Triage and **41.5×** for Tiered.
- **Direct measurements at batch size 64.** Neural Triage took 4.030 ms per shot in Table VI. RLD took 2.360 ms per shot, giving a ratio of **1.71×**.

All three ratios use mean time per shot. The 2.58 ms figure above is a single-shot median.

## BB ⟦144,12,12⟧

We simulated 12 rounds of the bivariate bicycle code (BB144) under circuit-level noise. RLD had the lowest estimated LER of the three decoders at all five physical error rates.

![BB144 results across five physical error rates. The left panel shows logical error rates with 95% confidence intervals. The right panel shows mean time per shot for RLD, Relay-BP, and BP+LSD.](figures/bb144.svg)

### Block failures and logical error rates

Each decoder column shows **block failures / shots**. The last two columns compare the estimated LERs.

| Physical error rate | RLD | Relay-BP | BP+LSD | Relay-BP / RLD | BP+LSD / RLD |
|---:|---:|---:|---:|---:|---:|
| 0.10% | 2 / 212,040,000 | 2 / 29,809,664 | 1 / 314,624 | 7.11× | 337× |
| 0.20% | 28 / 25,040,000 | 9 / 2,494,464 | 1 / 1,024 | 3.23× | 874× |
| 0.30% | 65 / 1,680,000 | 10 / 84,736 | 4 / 2,048 | 3.05× | 50.5× |
| 0.40% | 71 / 77,000 | 110 / 17,408 | 12 / 1,024 | 6.87× | 12.8× |
| 0.50% | 16 / 1,024 | 54 / 512 | 17 / 512 | 7.05× | 2.14× |

At *p* = 0.10%, RLD and Relay-BP each recorded only two failures, and BP+LSD recorded one. The ratios at this point carry substantial uncertainty. See the [95% confidence intervals for each decoder](data/accuracy.csv) when interpreting these point estimates.

### Mean time per shot

RLD ran on an RTX 3090 with a batch size of 64. Relay-BP used 44 worker processes on a Xeon 6986P-C. BP+LSD used 16 worker processes on a Xeon Gold 6330.

| Physical error rate | RLD (ms) | Relay-BP (ms) | BP+LSD (ms) | Relay-BP / RLD | BP+LSD / RLD |
|---:|---:|---:|---:|---:|---:|
| 0.10% | 2.35 | 77.54 | 422.73 | 33.00× | 179.88× |
| 0.20% | 3.85 | 99.80 | 873.22 | 25.91× | 226.73× |
| 0.30% | 8.38 | 145.43 | 1,434.61 | 17.34× | 171.09× |
| 0.40% | 33.58 | 584.33 | 2,493.64 | 17.40× | 74.27× |
| 0.50% | 451.21 | 1,972.59 | 5,534.48 | 4.37× | 12.27× |

At *p* = 0.10%, we timed 2,048 shots for RLD and 1,024 each for Relay-BP and BP+LSD. The [timing table](data/timing.csv) lists the sample sizes at every physical error rate.

## Verify the results

Run these commands from the repository root with Python 3. Both scripts use only the standard library and run on a CPU.

```bash
python3 verify.py
python3 figures.py
```

- [`verify.py`](verify.py) recomputes four summary tables from the recorded counts, timings, and published values. It compares the results with the included CSV files and prints `Verified all four tables.` on success.
- [`figures.py`](figures.py) regenerates both SVG figures from the summary tables and the individual latency measurements.

To overwrite the summary tables after updating the input records, run `python3 verify.py --write`. See the [experimental protocol](PROTOCOL.md) for the formulas, decoder settings, and data sources.

This repository supports verification of the reported statistics and figures. Rerunning the decoding experiments requires the original circuits, decoder implementations, and runtime environments.
