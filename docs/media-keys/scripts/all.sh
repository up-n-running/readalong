# Every test of the plugin, in parallel parts; prints totals and any failure.
cd "$1"; K=$2; PY=$HOME/.claude/plugins/data/readalong-readalong/server/.venv/bin/python
"$PY" -I -B - "$PWD" > $K/names <<'P'
import sys, unittest
sys.path.insert(0, sys.argv[1] + '/server'); import test_serve
ids = {}
for suite in unittest.defaultTestLoader.loadTestsFromModule(test_serve):
    for t in suite: ids.setdefault(type(t).__name__, []).append(type(t).__name__ + '.' + t._testMethodName)
print(sum(map(len, ids.values())), 'service tests', file=sys.stderr)
slow = ids.pop('SessionsTest', []) + ids.pop('UninstalledTest', []) + ids.pop('LifecycleTest', [])
groups = [slow[i::6] for i in range(6)] + [ids.pop('ServiceTest', [])] + [sum(ids.values(), [])]
for g in groups: print(' '.join('test_serve.' + n for n in g))
P
i=0; while read -r names; do i=$((i+1)); ( cd server && $PY -B -W ignore -m unittest $names > $K/g$i 2>&1 ) & done < $K/names
( "$(cat $K/claude-path)" plugin test . > $K/gp 2>&1 ) & wait
for f in $K/g[0-9]; do echo "$(grep '^Ran' $f) $(tail -1 $f)"; grep -A25 '^\(FAIL\|ERROR\)' $f; done; tail -3 $K/gp; grep '(fail)' $K/gp; rm -f $K/g[0-9] $K/gp; true
