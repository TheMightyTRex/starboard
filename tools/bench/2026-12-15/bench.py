#!/usr/bin/env python3
"""Idle memory and processor comparison, 15 December 2026 (DASH task: every item, a full and a lite install, an *arr stack, Plex and Emby).

usage (set BENCH_PLUGINS to a clone of the plug-ins repository; BENCH_OUT to where the results go):
  python3 bench.py all        # items, plug-ins, then stacks
  python3 bench.py items | plugins | stacks | clean | imageinfo

Method (same as 13 Nov and 11 Dec, so the figures can be set side by side):
 * every container is named bench-*, on the internal network bench-net-1215 (no way out), no published ports,
   fresh empty volume, so the live containers, data and ports are never touched;
 * settle, then one `docker stats --no-stream` call every 10 s for 3 minutes (18 readings);
 * memory = the MemUsage figure of docker stats (cgroup memory minus inactive file), in MiB;
 * processor = median of docker stats CPU %, and also the mean over the whole window from the cgroup's cpu.stat
   (more exact for the very small figures); both are a percentage of one core;
 * single items run 8 at a time, stacks run alone, one stack at a time, all containers together.
Plug-ins are run from their manifests exactly as measurements/measure.py did on 11 December (their own memory limits).
"""
import csv, json, os, re, shutil, socket, statistics, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure as M

OUT = os.environ.get('BENCH_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'))   # where the results are written
os.makedirs(OUT, exist_ok=True)
WT = os.environ.get('BENCH_PLUGINS', os.path.expanduser('~/starboard-plugins'))   # a clone of the starboard-plugins repository
NET = 'bench-net-1215'
BASE = os.path.expanduser('~/.cache/bench-2026-12-15')   # system disk: sqlite fails on the pool
M.BASE, M.NET, M.REPO = BASE, NET, WT
SETTLE_ITEM, SETTLE_STACK, NSAMP, GAP = 150, 180, 18, 10
LS = ['-e', 'PUID=1000', '-e', 'PGID=1000', '-e', 'TZ=Europe/London']

# name: (image, config mount, extra docker run args, port for the "ready" check)
APPS = {
 'starboard':   ('ghcr.io/themightytrex/starboard:0.45.0', '/data', ['-e', 'STARBOARD_PORT=8099', '-e', 'STARBOARD_DATA=/data', '-e', 'TZ=Europe/London'], 8099),
 'reelix-lite': ('ghcr.io/themightytrex/reelix:lite', '/config', [], 7700),
 'reelix-full': ('ghcr.io/themightytrex/reelix:full', '/config', [], 7700),
 'jellyfin':    ('lscr.io/linuxserver/jellyfin:latest', '/config', LS, 8096),
 'plex':        ('lscr.io/linuxserver/plex:latest', '/config', LS + ['-e', 'VERSION=docker'], 32400),
 'emby':        ('lscr.io/linuxserver/emby:latest', '/config', LS, 8096),
 'sonarr':      ('lscr.io/linuxserver/sonarr:latest', '/config', LS, 8989),
 'radarr':      ('lscr.io/linuxserver/radarr:latest', '/config', LS, 7878),
 'lidarr':      ('lscr.io/linuxserver/lidarr:latest', '/config', LS, 8686),
 'readarr':     ('lscr.io/linuxserver/readarr:develop', '/config', LS, 8787),
 'prowlarr':    ('lscr.io/linuxserver/prowlarr:latest', '/config', LS, 9696),
 'bazarr':      ('lscr.io/linuxserver/bazarr:latest', '/config', LS, 6767),
 'qbittorrent': ('lscr.io/linuxserver/qbittorrent:libtorrentv1-5.3.0_v1.2.20-ls138', '/config', LS + ['-e', 'WEBUI_PORT=8080'], 8080),
 'nzbget':      ('lscr.io/linuxserver/nzbget:latest', '/config', LS, 6789),
 'overseerr':   ('lscr.io/linuxserver/overseerr:latest', '/config', LS, 5055),
 'seerr':       ('ghcr.io/seerr-team/seerr:latest', '/app/config', [], 5055),
 'audiobookshelf': ('ghcr.io/advplyr/audiobookshelf:latest', '/config', ['-e', 'CONFIG_PATH=/config', '-e', 'METADATA_PATH=/config/metadata'], 80),
 'flaresolverr': ('alexfozor/flaresolverr:pr-1300-experimental', '', [], 8191),
}
CORE = ['qbittorrent', 'nzbget', 'bazarr']
STACKS = {
 'a-starboard-reelix-lite-jellyfin': ['starboard', 'reelix-lite', 'jellyfin'] + CORE,
 'b-starboard-reelix-full-jellyfin': ['starboard', 'reelix-full', 'jellyfin'] + CORE,
 'c-arr-jellyfin': ['sonarr', 'radarr', 'lidarr', 'prowlarr', 'seerr', 'jellyfin'] + CORE,
 'd-arr-plex': ['sonarr', 'radarr', 'lidarr', 'prowlarr', 'seerr', 'plex'] + CORE,
 'e-arr-emby': ['sonarr', 'radarr', 'lidarr', 'prowlarr', 'seerr', 'emby'] + CORE,
 'f-starboard-reelix-lite-plex': ['starboard', 'reelix-lite', 'plex'] + CORE,
 'g-starboard-reelix-lite-emby': ['starboard', 'reelix-lite', 'emby'] + CORE,
}
ITEM_BATCHES = [
 ['starboard', 'reelix-lite', 'reelix-full', 'jellyfin', 'plex', 'emby', 'qbittorrent', 'nzbget'],
 ['sonarr', 'radarr', 'lidarr', 'prowlarr', 'bazarr', 'overseerr', 'seerr'],
 ['audiobookshelf', 'flaresolverr'],
]
sh = M.sh

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

def ensure_net():
    if sh('docker', 'network', 'inspect', NET).returncode:
        sh('docker', 'network', 'create', '--internal', NET)

def clean():
    ids = sh('docker', 'ps', '-aq', '--filter', 'name=^bench-').stdout.split()
    if ids: sh('docker', 'rm', '-f', *ids)
    vols = sh('docker', 'volume', 'ls', '-q', '--filter', 'name=^bench-').stdout.split()
    if vols: sh('docker', 'volume', 'rm', '-f', *vols)

def final_clean():
    clean()
    sh('docker', 'network', 'rm', NET)
    if os.path.isdir(BASE):
        shutil.rmtree(BASE, ignore_errors=True)
        if os.path.isdir(BASE):
            sh('docker', 'run', '--rm', '-v', f'{os.path.dirname(BASE)}:/h', 'alpine:3.21', 'rm', '-rf', '/h/' + os.path.basename(BASE))

def start_app(name):
    img, mnt, extra, port = APPS[name]
    cn = f'bench-{name}'
    sh('docker', 'rm', '-f', cn); sh('docker', 'volume', 'rm', '-f', cn)
    vol = []
    if mnt:
        sh('docker', 'volume', 'create', cn)
        vol = ['-v', f'{cn}:{mnt}']
    r = sh('docker', 'run', '-d', '--name', cn, '--network', NET, '--restart', 'no', *vol, *extra, img)
    t0 = time.time()
    if r.returncode:
        log('START FAIL', cn, r.stderr.strip()[-300:]); return cn, None, None
    return cn, t0, port

def ready_probe(cn, t0, port, res):
    """seconds from docker run to: container health 'healthy' (if it has a health check); first TCP answer on its port."""
    hc = sh('docker', 'inspect', '-f', '{{if .Config.Healthcheck}}y{{end}}', cn).stdout.strip() == 'y'
    ready = health = None
    while time.time() - t0 < 240 and (ready is None or (hc and health is None)):
        ip = sh('docker', 'inspect', '-f', '{{(index .NetworkSettings.Networks "%s").IPAddress}}' % NET, cn).stdout.strip()
        if ready is None and ip and port:
            try:
                socket.create_connection((ip, port), 0.4).close(); ready = round(time.time() - t0, 1)
            except Exception: pass
        if hc and health is None:
            if sh('docker', 'inspect', '-f', '{{.State.Health.Status}}', cn).stdout.strip() == 'healthy': health = round(time.time() - t0, 1)
        if sh('docker', 'inspect', '-f', '{{.State.Running}}', cn).stdout.strip() != 'true': break
        time.sleep(0.5)
    res[cn] = dict(ready_s=ready, health_s=health, has_healthcheck=hc)

def mib(s):
    m = re.match(r'([\d.]+)\s*([KMG]i?)B', s.strip())
    v = float(m.group(1)); u = m.group(2)[0]
    return v * {'K': 1 / 1024, 'M': 1, 'G': 1024}[u]

def measure(names, settle, label, samples_csv):
    """names: container names. Returns {name: summary}."""
    cids = {n: sh('docker', 'inspect', '-f', '{{.Id}}', n).stdout.strip() for n in names}
    time.sleep(settle)
    load0 = open('/proc/loadavg').read().split()[:3]
    cpu0 = {n: int(re.search(r'usage_usec (\d+)', M.rd(M.cg(cids[n]) + '/cpu.stat')).group(1)) for n in names if M.rd(M.cg(cids[n]) + '/cpu.stat')}
    t0 = time.time()
    S = {n: [] for n in names}
    for _ in range(NSAMP):
        ts = time.time()
        out = sh('docker', 'stats', '--no-stream', '--format', '{{.Name}}|{{.MemUsage}}|{{.CPUPerc}}|{{.PIDs}}', *names).stdout
        for line in out.splitlines():
            a = line.split('|')
            if a[0] in S:
                S[a[0]].append((ts, mib(a[1].split('/')[0]), float(a[2].strip('%')), int(a[3])))
        time.sleep(max(0, GAP - (time.time() - ts)))
    t1 = time.time()
    load1 = open('/proc/loadavg').read().split()[:3]
    res = {}
    with open(samples_csv, 'a', newline='') as f:
        w = csv.writer(f)
        for n in names:
            for ts, m, c, p in S[n]: w.writerow([label, n, round(ts, 1), round(m, 2), c, p])
    for n in names:
        s = S[n]
        run = sh('docker', 'inspect', '-f', '{{.State.Running}}', n).stdout.strip()
        c1 = M.rd(M.cg(cids[n]) + '/cpu.stat'); cavg = None
        if c1 and n in cpu0:
            cavg = (int(re.search(r'usage_usec (\d+)', c1).group(1)) - cpu0[n]) / ((t1 - t0) * 1e6) * 100
        res[n] = dict(running=run, mem_median=statistics.median(x[1] for x in s) if s else None, mem_max=max(x[1] for x in s) if s else None,
                      mem_min=min(x[1] for x in s) if s else None, cpu_median=statistics.median(x[2] for x in s) if s else None,
                      cpu_mean_cgroup=cavg, pids=s[-1][3] if s else None, n=len(s))
    # per-time sums (for stacks)
    tot = []
    for i in range(NSAMP):
        row = [S[n][i] for n in names if i < len(S[n])]
        if row: tot.append((sum(r[1] for r in row), sum(r[2] for r in row)))
    res['_total'] = dict(mem_median=statistics.median(t[0] for t in tot), mem_max=max(t[0] for t in tot), mem_min=min(t[0] for t in tot),
                         cpu_median=statistics.median(t[1] for t in tot),
                         cpu_mean_cgroup=sum(v['cpu_mean_cgroup'] or 0 for k, v in res.items()), pids=sum(v['pids'] or 0 for v in res.values() if isinstance(v, dict) and v.get('pids')),
                         load_start=load0, load_end=load1, memavail_mib=int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) // 1024)
    return res

def image_row(img):
    i = json.loads(sh('docker', 'image', 'inspect', img).stdout or '[{}]')[0]
    lab = (i.get('Config') or {}).get('Labels') or {}
    ver = lab.get('org.opencontainers.image.version') or lab.get('build_version') or ''
    disk = sh('docker', 'image', 'ls', '--format', '{{.Size}}', img).stdout.split('\n')[0].strip()
    return dict(image=img, id=i.get('Id', '')[:19], digest=(i.get('RepoDigests') or [''])[0], version=ver[:60],
                size_inspect_mb=round(i.get('Size', 0) / 1e6), disk_shown=disk, created=(i.get('Created') or '')[:10])

def save(path, rows, header):
    new = not os.path.exists(path)
    with open(path, 'a', newline='') as f:
        w = csv.writer(f)
        if new: w.writerow(header)
        w.writerows(rows)

HDR = ['kind', 'name', 'image', 'containers', 'mem_median_mib', 'mem_min_mib', 'mem_max_mib', 'cpu_median_pct', 'cpu_mean_pct', 'pids', 'start_ready_s', 'start_healthy_s', 'running_at_end', 'load_avg_start', 'memavail_mib', 'date']

def run_items():
    ensure_net()
    for bi, batch in enumerate(ITEM_BATCHES):
        clean(); log('items batch', bi, batch)
        started = {}; probes = {}; th = []
        for n in batch:
            cn, t0, port = start_app(n)
            if t0:
                started[n] = cn
                t = threading.Thread(target=ready_probe, args=(cn, t0, port, probes)); t.start(); th.append(t)
        for t in th: t.join()
        names = list(started.values())
        for cn in names:
            if sh('docker', 'inspect', '-f', '{{.State.Running}}', cn).stdout.strip() != 'true':
                log('EXITED EARLY', cn, (sh('docker', 'logs', '--tail', '4', cn).stderr + sh('docker', 'logs', '--tail', '4', cn).stdout)[-300:])
        res = measure(names, SETTLE_ITEM, f'item:{bi}', f'{OUT}/raw/samples.csv')
        rows = []
        for n, cn in started.items():
            r = res[cn]; p = probes.get(cn, {}); img = APPS[n][0]
            rows.append(['item', n, img, 1, r['mem_median'], r['mem_min'], r['mem_max'], r['cpu_median'], r['cpu_mean_cgroup'], r['pids'], p.get('ready_s'), p.get('health_s'), r['running'], ' '.join(res['_total']['load_start']), res['_total']['memavail_mib'], '2026-12-15'])
            sh('docker', 'logs', cn); open(f'{OUT}/logs/{cn}.txt', 'w').write(sh('docker', 'logs', '--tail', '60', cn).stdout[-6000:])
        save(f'{OUT}/results-items.csv', rows, HDR)
        json.dump(res, open(f'{OUT}/raw/items-batch{bi}.json', 'w'), indent=1)
        clean()
    # image info
    rows = [list(image_row(v[0]).values()) for k, v in APPS.items() if sh('docker', 'image', 'inspect', v[0]).returncode == 0]
    save(f'{OUT}/images.csv', rows, ['image', 'id', 'digest', 'version', 'size_inspect_mb', 'disk_shown', 'created'])

def plugin_ids():
    return sorted(d for d in os.listdir(WT) if os.path.exists(f'{WT}/{d}/starboard-plugin.json'))

def run_plugins(per=8):
    ensure_net()
    ids = plugin_ids(); withc = []
    for i in ids:
        m = json.load(open(f'{WT}/{i}/starboard-plugin.json'))
        if m.get('containers'): withc.append(i)
        else: save(f'{OUT}/results-plugins.csv', [['plugin', i, m['name'] + ' ' + m['version'], 0, 0, 0, 0, 0, 0, 0, None, None, 'no container (styles only)', '', '', '2026-12-15']], HDR)
    # heavy ones apart: spread so a batch is not all Kavita, Tdarr and Calibre-Web
    heavy = ['kavita', 'tdarr', 'seerr', 'calibre-web', 'wizarr', 'uptime-kuma', 'maintainerr', 'jellystat']
    order = [i for i in withc if i in heavy] + [i for i in withc if i not in heavy]
    batches = [[] for _ in range((len(order) + per - 1) // per)]
    for k, i in enumerate(order): batches[k % len(batches)].append(i)
    imgs = {}
    for bi, ids_ in enumerate(batches):
        clean(); log('plugin batch', bi, ids_)
        allnames = []; groups = {}; probes = {}; th = []
        for i in ids_:
            m = json.load(open(f'{WT}/{i}/starboard-plugin.json')); sm = {}; groups[i] = (m, [])
            for c in sorted(m['containers'], key=lambda c: c['name'] != 'db'):
                nm, a = M.spec(i, c, m, sm)
                a[a.index('--name') + 1] = nm = nm.replace('mt-', 'bench-', 1)
                sh('docker', 'rm', '-f', nm)
                r = sh(*a); t0 = time.time()
                if r.returncode: log('START FAIL', nm, r.stderr.strip()[-200:])
                else:
                    allnames.append(nm); groups[i][1].append(nm); imgs[nm] = c['image']
                    t = threading.Thread(target=ready_probe, args=(nm, t0, None, probes)); t.start(); th.append(t)
                if c['name'] == 'db': time.sleep(8)
        for t in th: t.join()
        for nm in list(allnames):
            if sh('docker', 'inspect', '-f', '{{.State.Running}}', nm).stdout.strip() != 'true':
                log('EXITED EARLY', nm, (sh('docker', 'logs', '--tail', '4', nm).stderr)[-300:])
        res = measure(allnames, SETTLE_ITEM - 20, f'plugin:{bi}', f'{OUT}/raw/samples.csv') if allnames else {}
        rows = []
        for i, (m, nms) in groups.items():
            ok = [res[n] for n in nms]
            if not ok: continue
            s = lambda k: round(sum((r[k] or 0) for r in ok), 3)
            rows.append(['plugin', i, f"{m['name']} {m['version']}", ' + '.join(n.replace(f'bench-{i}-', '') for n in nms), round(s('mem_median'), 2), '', round(s('mem_max'), 2), s('cpu_median'), s('cpu_mean_cgroup'), sum(r['pids'] or 0 for r in ok), '', '', ' '.join(r['running'] for r in ok), ' '.join(res['_total']['load_start']), res['_total']['memavail_mib'], '2026-12-15'])
        save(f'{OUT}/results-plugins.csv', rows, HDR)
        json.dump(res, open(f'{OUT}/raw/plugins-batch{bi}.json', 'w'), indent=1)
        clean()
    rows = []
    for im in sorted(set(imgs.values())):
        r = image_row(im); rows.append([r['image'], r['id'], r['digest'], r['version'], r['size_inspect_mb'], r['disk_shown'], r['created']])
    save(f'{OUT}/images-plugins.csv', rows, ['image', 'id', 'digest', 'version', 'size_inspect_mb', 'disk_shown', 'created'])

def run_stacks():
    ensure_net()
    for sn, members in STACKS.items():
        clean(); log('stack', sn, members)
        started = {}; probes = {}; th = []
        for n in members:
            cn, t0, port = start_app(n)
            if t0:
                started[n] = cn
                t = threading.Thread(target=ready_probe, args=(cn, t0, port, probes)); t.start(); th.append(t)
        for t in th: t.join()
        names = list(started.values())
        res = measure(names, SETTLE_STACK, f'stack:{sn}', f'{OUT}/raw/samples.csv')
        t = res['_total']
        rows = [['stack', sn, '', len(names), round(t['mem_median'], 1), round(t['mem_min'], 1), round(t['mem_max'], 1), round(t['cpu_median'], 2), round(t['cpu_mean_cgroup'], 2), t['pids'], '', '', ' '.join(res[n]['running'] for n in names), ' '.join(t['load_start']), t['memavail_mib'], '2026-12-15']]
        for n, cn in started.items():
            r = res[cn]
            rows.append(['stack-member', f'{sn}/{n}', APPS[n][0], 1, round(r['mem_median'], 2), round(r['mem_min'], 2), round(r['mem_max'], 2), r['cpu_median'], round(r['cpu_mean_cgroup'] or 0, 3), r['pids'], probes.get(cn, {}).get('ready_s'), probes.get(cn, {}).get('health_s'), r['running'], '', '', '2026-12-15'])
        save(f'{OUT}/results-stacks.csv', rows, HDR)
        json.dump(res, open(f'{OUT}/raw/stack-{sn}.json', 'w'), indent=1)
        clean()

if __name__ == '__main__':
    what = sys.argv[1]
    os.makedirs(f'{OUT}/raw', exist_ok=True); os.makedirs(f'{OUT}/logs', exist_ok=True)
    try:
        if what in ('items', 'all'): run_items()
        if what in ('plugins', 'all'): run_plugins()
        if what in ('stacks', 'all'): run_stacks()
        if what == 'clean': final_clean()
    finally:
        if what != 'clean': clean()
    if what in ('all', 'clean'): final_clean()
    log('DONE', what)
