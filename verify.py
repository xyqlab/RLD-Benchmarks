"""Recompute the headline numbers using only Python 3's standard library."""
import argparse
import csv
import math
from pathlib import Path
from collections import defaultdict
from statistics import mean, median, stdev

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'


def read(filename):
    with (DATA / filename).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def ler(p, r=12, k=12):
    """Transform a block failure probability into the paper's LER."""
    return -math.expm1(math.log1p(-p) / r) / k


def cp(failures, n, alpha=.05):
    """Equal-tailed Clopper-Pearson limits, by inverting binomial CDFs.
    For these sparse data (at most 110 failures), directly sum the low tail.
    """
    def solve(u, wanted):
        lo, hi = 0., min(1., (u + 64 + 10 * math.sqrt(u + 1)) / n)
        for _ in range(80):
            x = (lo + hi) / 2
            term = total = math.exp(n * math.log1p(-x))
            for j in range(1, u + 1):
                term *= (n + 1 - j) / j * x / (1 - x)
                total += term
            if total > wanted:
                lo = x
            else:
                hi = x
        return (lo + hi) / 2
    lower = solve(failures - 1, 1 - alpha/2) if failures else 0.
    return lower, solve(failures, alpha/2)


def group(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys.split())].append(row)
    return groups


def count(rows, col):
    return sum(int(r[col]) for r in rows)


def accuracy():
    cols = 'code p decoder X_shots X_fails Z_shots Z_fails ler low95 high95'
    out = [cols.split()]
    values = {}
    groups = group(read('accuracy_runs.csv'), 'code p decoder')
    for key, rows in sorted(groups.items()):
        code, p, name = key
        assert len({r['run'] for r in rows}) == len(rows)
        (nx, fx), (nz, fz) = [
            (count(rs, 'shots'), count(rs, 'block_failures'))
            for rs in ([r for r in rows if r['basis'] == b] for b in 'XZ')]
        assert nx == nz > 0
        if code == 'Kasai1152':
            a, b = cp(fx, nx, .025), cp(fz, nz, .025)
            low, high = [(x + y) / 2 for x, y in zip(a, b)]
            rate = (fx/nx + fz/nz) / 2
            if name == 'RLD':
                assert count(rows, 'escalated') == 735
        else:
            low, high = cp(fx + fz, nx + nz)
            rate = (fx + fz) / (nx + nz)
        triplet = [ler(v, int(rows[0]['rounds']), int(rows[0]['k']))
                   for v in [rate, low, high]]
        values[key] = triplet[0]
        out.append([*key, nx, fx, nz, fz, *triplet])
    return out, values


def times():
    out = ['code p decoder device batch workers shots total_s ms_per_shot escalated'.split()]
    values = {}
    groups = group(read('timing_runs.csv'), 'code p decoder device batch workers')
    for key, rows in sorted(groups.items()):
        code, p, name, device, batch, workers = key
        if name == 'BP+LSD' and workers != '16':
            raise ValueError('Expected the 16-worker timing baseline')
        if name == 'Relay-BP' and workers != '44':
            raise ValueError('Expected the 44-worker Relay-BP baseline')
        n = count(rows, 'shots')
        t = math.fsum(float(r['wall_s']) for r in rows)
        ms = 1000 * t / n
        esc = count(rows, 'escalated') if name == 'RLD' else ''
        out.append([*key, n, t, ms, esc])
        values[code, p, name, batch or workers] = ms
        if code == 'Kasai1152' and batch == '128':
            reps = group(rows, 'run')
            assert len(reps) == 6
            means = [mean(1000 * float(r['wall_s']) / int(r['shots'])
                          for r in rows if r['run'].endswith('_'+str(j)))
                     for j in range(3)]
            print(f'Kasai B=128   {mean(means):.5f} ms/shot, SD {stdev(means):.5f} across 3 runs')
    return out, values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='regenerate summary CSVs')
    opt = parser.parse_args()
    acc, a = accuracy()
    timing, t = times()
    single = ['code p decoder platform batch shots median_ms mean_ms p99_ms'.split()]
    medians = {}
    for name, platform, size in [('RLD', 'RTX3090', 2000), ('Relay-BP', 'XeonGold6330-1thread', 500)]:
        raw = [r for r in read('kasai_single.csv') if r['decoder'] == name]
        samples = sorted(float(z['latency_ms']) for z in raw)
        assert len(samples) == size and sum(z['basis']=='X' for z in raw) == size // 2
        idx, weight = divmod(.99 * (len(samples)-1), 1)
        p99 = (1-weight)*samples[int(idx)] + weight*samples[int(idx)+1]
        medians[name] = median(samples)
        single.append(['Kasai1152', 0.015, name, platform, 1, size, medians[name], mean(samples), p99])
        print(f'Kasai {name} B=1  median {medians[name]:.5f}, mean {mean(samples):.5f}, P99 {p99:.5f} ms')
    results = ['code p metric comparator kind RLD_setup comparison_setup comparator_over_RLD'.split()]
    er = a['Kasai1152', '0.015', 'Relay-BP'] / a['Kasai1152', '0.015', 'RLD']
    factor = medians['Relay-BP'] / medians['RLD']
    results.append(['Kasai1152',0.015,'ler','Relay-BP','point_estimate','all','all',er])
    results.append(['Kasai1152',0.015,'median_ms','Relay-BP','cross_platform','B1','single CPU thread',factor])
    print(f'Kasai Relay-BP / RLD  LER {er:.3f}  median latency {factor:.3f}')
    for row in read('literature.csv'):
        for size in ('128','64'):
            baseline = float(row['ms_per_shot'])
            ratio = baseline / t['Kasai1152', '0.015', 'RLD', size]
            results.append(['Kasai1152', '0.015', 'ms_per_shot', row['decoder'],
                            'literature_'+row['type'], 'B'+size, 'Table '+row['table'], ratio])
            print(f"Kasai B={size:<4} {row['decoder']} Table {row['table']} / RLD = {ratio:.3f}")
    for p in ['0.001', '0.002', '0.003', '0.004', '0.005']:
        ms = t['BB144', p, 'RLD', '64']
        for name, workers in [('Relay-BP','44'), ('BP+LSD','16')]:
            er = a['BB144', p, name] / a['BB144', p, 'RLD']
            cpu = t['BB144', p, name, workers]
            results.append(['BB144', p, 'ler', name, 'point_estimate', 'all', 'all', er])
            results.append(['BB144', p, 'ms_per_shot', name, 'cross_platform', 'B64', workers+' workers', cpu/ms])
            print(f'BB144 p={float(p):.2%}  {name} / RLD  LER {er:.3f}  {workers} CPU workers / GPU {cpu/ms:.3f}')
    for filename, rows in [('accuracy.csv',acc), ('timing.csv',timing), ('single_summary.csv',single), ('ratios.csv',results)]:
        path = DATA / filename
        if opt.write:
            with path.open('w', newline='', encoding='utf-8') as handle:
                csv.writer(handle).writerows(rows)
        with path.open(encoding='utf-8',newline='') as handle:
            previous = list(csv.reader(handle))
        assert len(previous) == len(rows), filename
        for calculated, saved in zip(rows, previous):
            assert len(calculated) == len(saved)
            for x, y in zip(calculated, saved):
                assert str(x) == y or (isinstance(x,float) and math.isclose(x,float(y),rel_tol=1e-9)), (filename,x,y)
    print('Verified all four tables.')


if __name__ == '__main__':
    main()
