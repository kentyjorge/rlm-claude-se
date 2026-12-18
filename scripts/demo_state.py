#!/usr/bin/env python3
"""Shared demo ledger (.demo/state.json) with locked, atomic updates.

Every agent uses this instead of editing state.json by hand, so parallel subagents can't clobber each other.

  python3 -I scripts/demo_state.py init --org <alias>
  python3 -I scripts/demo_state.py show
  python3 -I scripts/demo_state.py get <dotted.path>
  python3 -I scripts/demo_state.py set <dotted.path> '<json>'
  python3 -I scripts/demo_state.py append <dotted.path> '<json>'        # lists: requests, decisions, issues
  python3 -I scripts/demo_state.py phase <name> <status> [--by A2] [--note TEXT] [--output '<json>']
  python3 -I scripts/demo_state.py skip <phase> [<phase> ...]
  python3 -I scripts/demo_state.py gate <G> [--open --by A1 --evidence TEXT]     # exit 0 = checks pass (and opened with --open)
  python3 -I scripts/demo_state.py lock browser acquire --by A2 --purpose TEXT   # exit 2 if held by another (<20 min old)
  python3 -I scripts/demo_state.py lock browser release --by A2
  python3 -I scripts/demo_state.py log <message> [--by A0]

DEMO_DIR (default ./.demo) holds state.json. Never store secrets in the ledger.
"""
import argparse, datetime, fcntl, json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, '.claude/skills/rc-00-demo-orchestrator/state-ledger.template.json')
DEMO = os.environ.get('DEMO_DIR', '.demo')
STATE = os.path.join(DEMO, 'state.json')
STATUSES = ('pending', 'running', 'blocked', 'done', 'failed', 'skipped')
# A gate passes when every listed phase is done or skipped. Gates ignore skipped phases.
GATE_PHASES = {
    'G0': ['A0-intake'],
    'G1': ['A1-org-defaults', 'A1-oauth', 'A1-pst'],
    'G2': ['A2-catalog', 'A2-usage', 'A2-pricing-sync'],
    'G2b': ['A2-bundles', 'A2-bundles-rules'],
    'G2c': ['A2-partner-pricing'],
    'G4': ['A5-clauses', 'A5-approvals', 'A5-slack-approve', 'A5-approval-orchestration'],
    'G3': ['A4-storyline', 'A4-revenue-dashboards', 'A4-arr-sku-insights', 'A4-billing-cockpit', 'A4-asset-portfolio', 'A4-txn-history', 'A4-billing-run', 'A4-usage-rating'],
    'DONE': ['A0-e2e', 'A0-click-path', 'A0-call-guide'],
}
DONE_NEEDS_GATES = ['G0', 'G1', 'G2', 'G2b', 'G2c', 'G4', 'G3']
LOCK_MAX_AGE_MIN = 20


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


class Ledger:
    def __enter__(self):
        os.makedirs(DEMO, exist_ok=True)
        self.lf = open(os.path.join(DEMO, 'state.lock'), 'w')
        fcntl.flock(self.lf, fcntl.LOCK_EX)
        self.d = json.load(open(STATE)) if os.path.exists(STATE) else None
        return self

    def save(self, by, msg):
        self.d['updatedAt'] = now()
        self.d['log'].append(f'{self.d["updatedAt"]} {by} {msg}')
        fd, tmp = tempfile.mkstemp(dir=DEMO, prefix='state.', suffix='.tmp')
        with os.fdopen(fd, 'w') as f:
            json.dump(self.d, f, indent=2)
        os.replace(tmp, STATE)

    def __exit__(self, *a):
        fcntl.flock(self.lf, fcntl.LOCK_UN)
        self.lf.close()


def walk(d, path, create=False):
    keys = path.split('.')
    for k in keys[:-1]:
        if k not in d:
            if not create:
                raise KeyError(path)
            d[k] = {}
        d = d[k]
    return d, keys[-1]


def need(L):
    if L.d is None:
        sys.exit('no ledger: run `demo_state.py init --org <alias>` first')


def gate_report(d, g):
    rows, ok = [], True
    for p in GATE_PHASES[g]:
        st = d['phases'].get(p, {}).get('status', 'pending')
        good = st in ('done', 'skipped')
        ok &= good
        rows.append((p, st, good))
    if g == 'DONE':
        for pg in DONE_NEEDS_GATES:
            good = d['gates'][pg]['status'] == 'open'
            ok &= good
            rows.append((f'gate {pg}', d['gates'][pg]['status'], good))
        for n, v in d['phases'].items():
            if n not in GATE_PHASES['DONE'] and v['status'] not in ('done', 'skipped'):
                ok = False
                rows.append((n, v['status'], False))
    return ok, rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('init'); s.add_argument('--org', required=True); s.add_argument('--force', action='store_true')
    sub.add_parser('show')
    s = sub.add_parser('get'); s.add_argument('path')
    for c in ('set', 'append'):
        s = sub.add_parser(c); s.add_argument('path'); s.add_argument('value'); s.add_argument('--by', default='A0')
    s = sub.add_parser('phase'); s.add_argument('name'); s.add_argument('status', choices=STATUSES)
    s.add_argument('--by', default='A0'); s.add_argument('--note'); s.add_argument('--output')
    s = sub.add_parser('skip'); s.add_argument('names', nargs='+')
    s = sub.add_parser('gate'); s.add_argument('g', choices=list(GATE_PHASES)); s.add_argument('--open', action='store_true')
    s.add_argument('--by', default='A0'); s.add_argument('--evidence')
    s = sub.add_parser('lock'); s.add_argument('name', choices=['browser']); s.add_argument('action', choices=['acquire', 'release'])
    s.add_argument('--by', required=True); s.add_argument('--purpose', default='')
    s = sub.add_parser('log'); s.add_argument('message'); s.add_argument('--by', default='A0')
    a = ap.parse_args()

    with Ledger() as L:
        if a.cmd == 'init':
            if L.d and not a.force:
                sys.exit('ledger exists (use --force to replace)')
            L.d = json.load(open(TEMPLATE))
            L.d.update(createdAt=now(), status='running')
            L.d['org']['alias'] = a.org
            L.save('A0', f'init for org {a.org}')
            print(STATE)
            return
        need(L)
        d = L.d
        if a.cmd == 'show':
            print(f'status={d["status"]} org={d["org"]["alias"]} updated={d["updatedAt"]}')
            for g, v in d['gates'].items():
                print(f'gate {g:5} {v["status"]}')
            for p, v in d['phases'].items():
                if v['status'] != 'skipped':
                    print(f'phase {p:24} {v["status"]:8} {v["rcId"] or ""}')
            lk = d['locks']['browser']
            print(f'browser lock: {lk["holder"] or "free"}')
            print(f'open requests: {sum(1 for r in d["requests"] if not r.get("doneAt"))}')
        elif a.cmd == 'get':
            o, k = walk(d, a.path); print(json.dumps(o[k], indent=2))
        elif a.cmd in ('set', 'append'):
            o, k = walk(d, a.path, create=True); v = json.loads(a.value)
            if a.cmd == 'set':
                o[k] = v
            else:
                o.setdefault(k, []).append(v)
            L.save(a.by, f'{a.cmd} {a.path}')
        elif a.cmd == 'phase':
            if a.name not in d['phases']:
                sys.exit(f'unknown phase {a.name}')
            p = d['phases'][a.name]; p['status'] = a.status
            if a.status == 'running' and not p['startedAt']:
                p['startedAt'] = now()
            if a.status in ('done', 'failed', 'skipped'):
                p['finishedAt'] = now()
            if a.note:
                p['notes'].append(a.note)
            if a.output:
                p['outputs'].update(json.loads(a.output))
            L.save(a.by, f'{a.name} {a.status}' + (f': {a.note}' if a.note else ''))
        elif a.cmd == 'skip':
            for n in a.names:
                d['phases'][n]['status'] = 'skipped'; d['phases'][n]['finishedAt'] = now()
            L.save('A0', 'skipped ' + ','.join(a.names))
        elif a.cmd == 'gate':
            ok, rows = gate_report(d, a.g)
            for n, st, good in rows:
                print(f'{"ok  " if good else "WAIT"} {n}: {st}')
            if not ok:
                print(f'gate {a.g}: NOT ready'); sys.exit(1)
            if a.open:
                if not a.evidence:
                    sys.exit('--open needs --evidence')
                g = d['gates'][a.g]; g.update(status='open', openedBy=a.by, openedAt=now()); g['evidence'].append(a.evidence)
                L.save(a.by, f'gate {a.g} open')
            print(f'gate {a.g}: ready' + (' (opened)' if a.open else ''))
        elif a.cmd == 'lock':
            lk = d['locks']['browser']
            if a.action == 'acquire':
                if lk['holder'] and lk['holder'] != a.by:
                    age = (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.strptime(lk['since'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc)).total_seconds() / 60
                    if age < LOCK_MAX_AGE_MIN:
                        print(f'browser held by {lk["holder"]} for {age:.0f} min ({lk["purpose"]})'); sys.exit(2)
                lk.update(holder=a.by, since=now(), purpose=a.purpose)
                L.save(a.by, 'browser lock acquired')
            else:
                if lk['holder'] not in (None, a.by):
                    sys.exit(f'lock held by {lk["holder"]}, not {a.by}')
                lk.update(holder=None, since=None, purpose=None)
                L.save(a.by, 'browser lock released')
        elif a.cmd == 'log':
            L.save(a.by, a.message)


main()
