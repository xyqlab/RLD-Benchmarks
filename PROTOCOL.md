# Experimental protocol

[Back to the benchmarks](README.md) · [Input records and summary tables](#data-files) · [Data sources](#data-sources)

## Memory experiments

We simulated quantum memory in the X and Z bases separately. One **shot** covers all rounds of error correction for one code block in one basis.

| Code | Logical qubits | Rounds | Noise model | Error probabilities |
|---|---:|---:|---|---|
| Kasai ⟦1152,580⟧ | 580 | 8 | Phenomenological | Data errors at *p* = 0.015 and measurement errors at *q* = 4 × *p* / 3 |
| Bivariate bicycle ⟦144,12,12⟧ (BB144) | 12 | 12 | Uniform circuit-level | *p* = 0.001, 0.002, 0.003, 0.004, or 0.005 |

The CSV files store probabilities as decimals. For example, `0.001` in a CSV corresponds to 0.10% in the [README](README.md).

## Logical error rate

A **block failure** occurs when the decoder finds no valid correction or predicts at least one logical observable incorrectly. A shot with multiple incorrect logical predictions still counts as one block failure.

Let *P* be the block failure probability, *r* the number of rounds, and *k* the number of logical qubits in the block. We normalize the block failure probability to obtain the logical error rate (LER) per logical qubit per round.

$$
\mathrm{LER} = \frac{1 - (1 - P)^{1/r}}{k}
$$

### Estimation and confidence intervals

**Kasai.** We divide the number of block failures by the number of shots in each basis, then average the X and Z failure rates with equal weights. For each basis, we compute a two-sided 97.5% Clopper–Pearson interval. We average the two lower endpoints and the two upper endpoints separately, then apply the LER formula to each average. The Bonferroni bound gives at least 95% joint coverage for the two basis-specific intervals.

**BB144.** The X and Z bases have equal shot counts. We pool the failures and shots across both bases and estimate *P* as total failures divided by total shots. Under the pooled binomial model, we compute a two-sided 95% Clopper–Pearson interval for *P* and apply the LER formula to both endpoints.

Each reported interval applies to one decoder at one physical error rate. The intervals do not provide simultaneous coverage across the noise sweep. We report ratios of point estimates without confidence intervals for the ratios themselves.

## Baseline decoders

### Relay-BP

Both benchmarks use the standard Relay-BP configuration without localized statistics decoding (LSD) post-processing. A shot counts as a failure if the decoder cannot satisfy the detector constraints.

| Parameter | Kasai | BB144 |
|---|---:|---:|
| Initial belief propagation iterations | 100 | 100 |
| Maximum absolute log-likelihood ratio | 30 | 30 |
| Iterations per subsequent segment | 60 | 60 |
| Maximum number of segments | 300 | 300 |
| Number of convergences required to stop | 1 | 5 |

### BP+LSD

The BB144 comparison uses belief propagation followed by localized statistics decoding with order-10 LSD-CS.

## Timing measurements

We collected accuracy and timing data separately. The device, worker count, and sample size in each timing row apply only to that measurement. The BB144 accuracy data include runs across several GPU models and CPU worker counts. Some accuracy runs lack complete records of the software version and belief propagation scaling settings.

### RLD on GPU

All dedicated RLD timing runs used a single RTX 3090. At the start of each measurement, the input syndromes were in host memory. The measured time covers decoding, logical readout, transfer of results back to the host, and GPU synchronization. Sampling, model construction, and compilation took place before timing.

The batch size *B* is the number of shots the decoder processes together internally. A single call may process multiple batches.

### Kasai single-shot latency

With *B* = 1, each timed call decodes one complete code block. We timed 1,000 RLD shots per basis and the first 250 Relay-BP shots per basis. Relay-BP ran on one thread of a Xeon Gold 6330.

For each decoder, we combine the X and Z timings and sort all *N* observations. We compute the 99th percentile (P99) by linear interpolation at the zero-based position `0.99 × (N − 1)`. The [latency figure](figures/kasai.svg) shows the cumulative distribution of these measurements.

### Mean time per shot

For each configuration, we sum elapsed wall time across runs and divide by the total number of timed shots. The [timing summary](data/timing.csv) reports this mean in milliseconds. For Kasai at *B* = 128, [`verify.py`](verify.py) also reports the sample standard deviation of the three run means.

| Benchmark | Decoder | Hardware | Configuration |
|---|---|---|---|
| Kasai | RLD | RTX 3090 | Batch sizes 64 and 128 |
| BB144 | RLD | RTX 3090 | Batch size 64 |
| BB144 | Relay-BP | Xeon 6986P-C | 44 worker processes |
| BB144 | BP+LSD | Xeon Gold 6330 | 16 worker processes |

### Published Kasai timings

The Neural Triage and Tiered results come from [Hu et al., arXiv:2610.40490v2](https://arxiv.org/pdf/2610.40490v2). [Table I](https://arxiv.org/pdf/2610.40490v2#page=4) estimates mean time per shot from the cost of each stage and its probability of running. [Table VI](https://arxiv.org/pdf/2610.40490v2#page=22) reports a direct measurement for Neural Triage at batch size 64. See [Appendix D.3](https://arxiv.org/pdf/2610.40490v2#page=23) for the timing procedure.

These ratios compare the configurations each study used. They cannot establish the speedup on identical hardware.

## Comparison ratios

Every entry in [ratios.csv](data/ratios.csv) divides the baseline value by the corresponding RLD value. The calculation uses unrounded values, so dividing the rounded numbers in the README may give a slightly different result.

| Metric in the CSV | Quantity compared |
|---|---|
| `ler` | Estimated logical error rate per logical qubit per round |
| `median_ms` | Median single-shot latency in milliseconds |
| `ms_per_shot` | Mean wall time in milliseconds per shot |

## Data files

### Input records

| File | Contents |
|---|---|
| [accuracy_runs.csv](data/accuracy_runs.csv) | 1,968 records with code, physical error rate, rounds, logical qubits, decoder, basis, shots, and block failures. Kasai RLD records also count shots that triggered a deeper search. BB144 records identify the GPU model or indicate CPU collection. |
| [kasai_single.csv](data/kasai_single.csv) | 2,000 RLD and 500 Relay-BP single-shot latencies in milliseconds, indexed by decoder, measurement basis, and shot number within that basis. |
| [timing_runs.csv](data/timing_runs.csv) | 38 records for batched or multiprocess runs, separated by measurement basis. Wall time is in seconds. A blank field indicates a missing or inapplicable value. |
| [literature.csv](data/literature.csv) | Published results with source links, table numbers, hardware, batch sizes, and the distinction between estimated and directly measured timings. |

### Summary tables

| File | Contents |
|---|---|
| [accuracy.csv](data/accuracy.csv) | Shot and failure counts by basis, estimated LER, and confidence limits. |
| [single_summary.csv](data/single_summary.csv) | Number of timed shots, mean, median, and P99 latency for each Kasai decoder. |
| [timing.csv](data/timing.csv) | Timed shots, total wall time in seconds, and mean milliseconds per shot for each configuration. |
| [ratios.csv](data/ratios.csv) | Baseline-to-RLD ratios for each available comparison, with the measurement type and configurations. |

Follow the [verification instructions](README.md#verify-the-results) to recompute these tables and regenerate both figures.

## Data sources

The experimental records come from archive revision `6173a2d`. The file names below identify the original runs within the archive, relative to `ulti/results/paper_examples`. The CSV files in this repository contain all the records needed to verify the tables.

- **Kasai RLD.** The dataset includes 16 accuracy runs, the single-shot timing runs, and the batch-size scaling runs at *B* = 128. The *B* = 64 comparison comes from a separate noise sweep.
- **Kasai Relay-BP.** The X and Z counts come from the length-1152 entry at *p* = 0.015 in `kasai_ext/relay_ext_results.json`. The single-shot timings come from `encoded_state_std/timing_p0.015/cpu_latency_chen_p96_{X,Z}_relay_s1c.json`.
- **BB144.** Accuracy counts include full-model shots from the initial and follow-up runs. GPU timings come from runs of the optimized implementation that reused the initial random seeds. For each CPU baseline, we aggregate wall times at the worker count listed above.
- **BB144 Relay-BP.** The accuracy records combine `baselines_relay_std.json` with full-model runs using the same settings in `bb144_sup/results`. No two runs shared the same combination of measurement basis, physical error rate, and random seed. All five timing points come from the 44-worker runs in `baselines_relay_std.json`.
