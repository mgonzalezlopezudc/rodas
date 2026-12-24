from pathlib import Path
import runpy, os, json,subprocess,sys
measure=runpy.run_path("tests/benchmark-workers.py")["measure"]
out=Path(sys.argv[1])
out.mkdir()
files=subprocess.check_output(["git","ls-files","tests/*.test"],text=True).splitlines()
a="tests/misc/sumo/AutomotiveEventChainCanvasVisualizer_1.test"
b="tests/protocol/can/Iso11898FaultInjection.test"
original={p:Path(p).read_text() for p in (a,b)}
def variant(changed):
    for p,s in original.items():
        key='sim-time-limit = '
        extra='**.scalar-recording = false\n**.vector-recording = false\n'
        if p==a: extra='**.scalar-recording = false\ncmdenv-log-simulation = false\ncmdenv-log-finalization = true\n'
        Path(p).write_text(s.replace(key,extra+key) if changed else s)
subprocess.run(['lscpu'])
ref=measure(out,files,None,'profile',4,True,True)
elapsed={r['fixture']:r['elapsed_s'] for r in map(json.loads,(out/'profile.jsonl').read_text().splitlines())}
ordered=sorted(files,key=lambda p:-elapsed[p])
pair=measure(out,[a,b],None,'pilot',2,True,True)
for i,seq in enumerate(((1,0),(0,1),(1,0))):
    for flag in seq:
        variant(flag)
        measure(out,[a,b],pair,f'pair{i}-{flag}',2,True,True)
variant(0)
for i,seq in enumerate(((0,1),(1,0),(0,1))):
    for flag in seq:
        selection=ordered if flag else files
        measure(out,selection,ref,f'order{i}-{flag}',4,True)
