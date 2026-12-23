"""Compare one or more MeloNX logs. Uses separate non-overlapping reporting streams."""
import argparse, csv, re, sys
from pathlib import Path

def metrics(lines):
    total = steady = long_frames = hitches = windows = timeouts = waits = 0
    worst = 0.0
    serious = ""
    pauses, heaps, queued, service = [], [], [], []
    for line in lines:
        m = re.search(r'frame intervals over 30 s \(display timestamps\): <12ms=(\d+), ~16ms=(\d+), ~33ms=(\d+), ~50ms=(\d+), >58ms=(\d+)', line)
        if m:
            counts = list(map(int, m.groups()))
            total += sum(counts)
            steady += counts[2]
            long_frames += counts[4]
        m = re.search(r'headroom \(per second over [\d.]+ s\).*over 100 ms=(\d+)', line)
        if m:
            windows += 1
            hitches += int(m[1])
        m = re.search(r'graphics pipeline demand wait ([\d.]+) ms', line)
        if m:
            waits += 1
            timeouts += int('timed out' in line)
            worst = max(worst, float(m[1]))
        m = re.search(r'\] (\d+:\d+:\d+)\.\d+ .*thermal state .*?(?:-> |changed to |start: )Serious', line)
        gc = re.search(r'GC over 60 s .*pause=(\d+) ms, heap=(\d+) MiB', line)
        if gc:
            pauses.append(int(gc[1]))
            heaps.append(int(gc[2]))
        work = re.search(r'M2 .*worker=\d+ queued=([\d.]+)ms service=([\d.]+)ms', line)
        if work:
            queued.append(float(work[1]))
            service.append(float(work[2]))
        if m and not serious:
            serious = m[1]
    return (total, round(100*steady/total, 3) if total else '', long_frames if total else '',
            windows, hitches if windows else '', waits, timeouts, worst if waits else '', serious, sum(pauses) if pauses else '', max(heaps, default=''), max(queued, default=''), max(service, default=''))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+', type=Path)
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['file','session','display_samples','pct_33ms','over58ms','headroom_windows','over100ms','logged_demand_waits','timeouts','max_demand_ms','first_serious','gc_pause_sum_ms','max_sampled_heap_MiB','max_logged_queue_ms','max_logged_service_ms'])
    for path in parser.parse_args().logs:
        data = path.read_text(encoding='utf-8-sig', errors='replace')
        parts = re.split(r'(?m)^LOG \d+ of \d+:', data)
        for i, block in enumerate(parts[1:] if len(parts)>1 else parts, 1):
            out.writerow([path.name,i,*metrics(block.splitlines())])
