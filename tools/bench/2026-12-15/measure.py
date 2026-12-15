#!/usr/bin/env python3
"""Idle memory and processor measurement for Starboard and its plug-ins (11 December 2026).
usage: measure.py bare | measure.py batch id1 id2 ...   (results appended to results.jsonl in BENCH_OUT; used by bench.py)
Each plug-in is run from its manifest in an isolated internal network, empty data dirs, no live data."""
import json, os, re, secrets, subprocess, sys, time, statistics
BASE = os.path.expanduser('~/.cache/mem-2026-12-11')  # system disk: sqlite fails on the pool (no such device)
REPO = os.path.expanduser('~/src/starboard-plugins')
RES = os.environ.get('BENCH_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')) + '/results.jsonl'
NET = 'memtest-net'
def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, **k)
def ensure_net():
    if sh('docker', 'network', 'inspect', NET).returncode:
        sh('docker', 'network', 'create', '--internal', NET)
def cg(cid): return f'/sys/fs/cgroup/system.slice/docker-{cid}.scope'
def rd(p):
    try: return open(p).read()
    except Exception: return ''
def procs(cid):
    out = []
    for pid in rd(cg(cid) + '/cgroup.procs').split():
        st = rd(f'/proc/{pid}/status')
        m = re.search(r'VmRSS:\s+(\d+)', st); h = re.search(r'VmHWM:\s+(\d+)', st)
        if m: out.append((int(pid), int(m.group(1)), int(h.group(1)) if h else 0))
    return out
def sample(name, cid, firstpid):
    ms = rd(cg(cid) + '/memory.stat')
    inactive = int(re.search(r'^inactive_file (\d+)', ms, re.M).group(1)) if ms else 0
    cur = int(rd(cg(cid) + '/memory.current') or 0)
    peak = int(rd(cg(cid) + '/memory.peak') or 0)
    mo = re.search(r'usage_usec (\d+)', rd(cg(cid) + '/cpu.stat')); cpu = int(mo.group(1)) if mo else 0
    pr = procs(cid)
    p1 = [p for p in pr if p[0] == firstpid]
    return dict(t=time.time(), working_set=cur - inactive, current=cur, peak=peak, cpu_usec=cpu,
                rss_pid1=p1[0][1] * 1024 if p1 else 0, hwm_pid1=p1[0][2] * 1024 if p1 else 0,
                rss_all=sum(p[1] for p in pr) * 1024, nproc=len(pr))
def run_set(label, names, idle=120, n=5, gap=30):
    cids = {}; pids = {}
    for nm in names:
        cids[nm] = sh('docker', 'inspect', '-f', '{{.Id}}', nm).stdout.strip()
        pids[nm] = int(sh('docker', 'inspect', '-f', '{{.State.Pid}}', nm).stdout.strip() or 0)
    time.sleep(idle)
    S = {nm: [] for nm in names}
    ds = []
    for i in range(n):
        for nm in names:
            S[nm].append(sample(nm, cids[nm], pids[nm]))
        r = sh('docker', 'stats', '--no-stream', '--format', '{{.Name}}|{{.MemUsage}}|{{.CPUPerc}}', *names).stdout
        ds.append(r)
        if i < n - 1: time.sleep(gap)
    out = {}
    for nm in names:
        s = S[nm]; alive = sh('docker', 'inspect', '-f', '{{.State.Running}}', nm).stdout.strip()
        cpu = [(s[i + 1]['cpu_usec'] - s[i]['cpu_usec']) / ((s[i + 1]['t'] - s[i]['t']) * 1e6) * 100 for i in range(len(s) - 1)]
        ws = [x['working_set'] / 1048576 for x in s]
        dmem = []
        for r in ds:
            for line in r.splitlines():
                a = line.split('|')
                if a[0] == nm: dmem.append(a[1].split('/')[0].strip())
        out[nm] = dict(running=alive, ws_mib=[round(x, 2) for x in ws], ws_median=round(statistics.median(ws), 2),
                       docker_stats=dmem, rss_median=round(statistics.median([x['rss_pid1'] for x in s]) / 1048576, 2),
                       rss_all_median=round(statistics.median([x['rss_all'] for x in s]) / 1048576, 2),
                       hwm_pid1=round(max(x['hwm_pid1'] for x in s) / 1048576, 2),
                       cg_peak=round(max(x['peak'] for x in s) / 1048576, 2),
                       cpu_pct=[round(c, 2) for c in cpu], cpu_median=round(statistics.median(cpu), 2) if cpu else None,
                       nproc=s[-1]['nproc'])
    return out
def spec(pid_, c, m, secrets_map):
    name = f'mt-{pid_}-{c["name"]}'
    d = f'{BASE}/data/{pid_}/{c["name"]}'
    os.makedirs(d, exist_ok=True); os.chmod(d, 0o777)
    run = f'{BASE}/data/{pid_}/run'; os.makedirs(run, exist_ok=True); open(run + '/key', 'w').write(secrets.token_hex(16))
    def sub(s):
        return re.sub(r'\{secret:([a-z_0-9]+)\}', lambda mo: secrets_map.setdefault(mo.group(1), secrets.token_hex(16)), str(s))
    a = ['docker', 'run', '-d', '--name', name, '--network', NET, '--network-alias', f'plugin-{pid_}-{c["name"]}',
         '--restart', 'no', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true']
    u = c.get('user', '1000:1000'); u = '1000:1000' if u == 'media' else u
    if pid_ == 'tdarr':
        a = [x for x in a if x not in ('--cap-drop', 'ALL', '--read-only')]; a += ['-e', 'PUID=1000', '-e', 'PGID=1000']  # s6 image needs root start
    else: a += ['--user', u]
    r = m.get('resources', {}).get(c['name'], {})
    a += ['--memory', f'{r.get("memory", 128)}m', '--cpus', str(r.get('cpus', 0.5)), '--pids-limit', str(r.get('pids', 64))]
    a += ['--tmpfs', '/tmp:size=64m']
    for t in c.get('tmpfs', []): a += ['--tmpfs', t + ':exec,mode=1777']
    datamount = False
    for v in c.get('volumes', []):
        src, _, rest = v.partition(':')
        if src == 'data' or src.startswith('data/'):
            sub_ = src[5:] if src.startswith('data/') else ''
            host = f'{d}/{sub_}'.rstrip('/'); os.makedirs(host, exist_ok=True); os.chmod(host, 0o777)
            tgt = rest if rest else '/data'
            if src == 'data': datamount = d
            a += ['-v', f'{host}:{tgt}']
        else:
            host = f'{BASE}/data/{pid_}/vol-' + src.replace('/', '-'); os.makedirs(host, exist_ok=True); os.chmod(host, 0o777)
            ro = ':ro' if rest == 'ro' else ''
            a += ['-v', f'{host}:/{src}{ro}']
    if datamount:
        for fn, body in c.get('files', {}).items():
            open(f'{datamount}/{fn}', 'w').write(sub(body))
    a += ['-v', f'{run}:/run/starboard:ro']
    env = dict(STARBOARD_API='http://starboard-memtest:8099/api/v1/', STARBOARD_API_KEY_FILE='/run/starboard/key')
    for k, v in c.get('env', {}).items(): env[k] = sub(v)
    for k, v in env.items(): a += ['-e', f'{k}={v}']
    if c.get('entrypoint'): a += ['--entrypoint', c['entrypoint'][0]]
    a.append(c['image'])
    if c.get('entrypoint'): a += c['entrypoint'][1:]
    if c.get('command'): a += c['command']
    return name, a
def start_bare():
    ensure_net()
    d = f'{BASE}/bare-data'; os.makedirs(d, exist_ok=True); os.chmod(d, 0o777)
    sh('docker', 'rm', '-f', 'starboard-memtest')
    r = sh('docker', 'run', '-d', '--name', 'starboard-memtest', '--user', '1000:1000', '--read-only', '--tmpfs', '/tmp',
           '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true', '--memory', '512m', '--pids-limit', '200',
           '-p', '127.0.0.1:8099:8099', '-v', f'{d}:/data', '-e', 'STARBOARD_PORT=8099', '-e', 'STARBOARD_DATA=/data',
           '-e', 'TZ=Europe/London', '-e', 'STARBOARD_REPO=TheMightyTRex/starboard', 'starboard:local')
    print(r.stdout.strip()[:12], r.stderr.strip()); sh('docker', 'network', 'connect', NET, 'starboard-memtest')
def record(rec):
    rec['date'] = '2026-12-11'
    open(RES, 'a').write(json.dumps(rec) + '\n')
if __name__ == '__main__':
    ensure_net()
    if sys.argv[1] == 'bare':
        start_bare()
        o = run_set('bare', ['starboard-memtest'])
        record(dict(kind='bare', name='Starboard 0.44.0 (bare, empty data, no plug-ins)', res=o['starboard-memtest'], method='isolated starboard:local, own empty data dir, port 8099, 512 MiB'))
        print(json.dumps(o))
        if os.environ.get('LIVE'):
            o2 = run_set('live', ['starboard'], idle=0)
            record(dict(kind='live', name='Starboard 0.44.0 (live data and plug-ins attached)', res=o2['starboard'], method='live container sampled in place'))
            print(json.dumps(o2))
    else:
        ids = sys.argv[2:]; allnames = []; groups = {}
        for i in ids:
            m = json.load(open(f'{REPO}/{i}/starboard-plugin.json')); sm = {}; groups[i] = (m, [])
            for c in sorted(m.get('containers', []), key=lambda c: c['name'] != 'db'):
                nm, a = spec(i, c, m, sm)
                sh('docker', 'rm', '-f', nm)
                r = sh(*a)
                if r.returncode: print('START FAIL', nm, r.stderr.strip()[-200:])
                else: allnames.append(nm); groups[i][1].append(nm)
                if c['name'] == 'db': time.sleep(8)
        time.sleep(15)
        for nm in list(allnames):
            if sh('docker', 'inspect', '-f', '{{.State.Running}}', nm).stdout.strip() != 'true':
                print('EXITED EARLY', nm, sh('docker', 'logs', '--tail', '3', nm).stdout[-200:], sh('docker', 'logs', '--tail', '3', nm).stderr[-300:])
        o = run_set('batch', allnames, idle=105) if allnames else {}
        for i, (m, nms) in groups.items():
            record(dict(kind='plugin', id=i, name=m['name'], version=m['version'], containers=nms, res={n: o[n] for n in nms}, method='manifest container(s) run in isolated internal network; empty data; no API key accepted'))
        for nm in allnames: sh('docker', 'rm', '-f', nm)
        print(json.dumps({k: (v['ws_median'], v['cpu_median'], v['running']) for k, v in o.items()}))
