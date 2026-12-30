import sys; sys.dont_write_bytecode=True; sys.path.insert(0,sys.argv[1]); import seen
if len(sys.argv)>2:
    for _ in sys.stdin: h=seen.holder(); print(h[0] if h else 0,flush=True)
else: h=seen.holder(); print(h[0] if h else 0)
