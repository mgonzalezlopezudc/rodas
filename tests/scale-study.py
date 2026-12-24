import json,os,sys,subprocess,statistics,time
from pathlib import Path
slot=int(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir()
mode=os.environ['MODE']
weights=json.loads(Path('tests/'+mode+'-weights.json').read_text())
files=subprocess.check_output(['git','ls-files','tests/*.test'],text=True).splitlines()
def run(name,cmd):
    with (out/(name+'.log')).open('w') as stream:
        subprocess.run(['python3','tests/performance.py','measure',out/(name+'.json'),*cmd],stdout=stream,stderr=subprocess.STDOUT,check=True)
(out/'cpu.txt').write_text(next(x for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')))
for jobs in ((1,2,4),(2,4,1),(4,1,2))[slot]:
    run(f'smoke{jobs}',['tests/smoke','--jobs',str(jobs)])
os.environ['OMNETPP_NED_PACKAGE_EXCLUSIONS']='inet.examples;inet.showcases;inet.tutorials'
for size in ((2,3),(3,2),(3,1))[slot]:
    groups=[[] for i in range(size)]
    costs=[0]*size
    typical=statistics.median(weights.values())
    for f in sorted(files,key=lambda x:-weights.get(x,typical)):
        i=costs.index(min(costs))
        groups[i].append(f)
        costs[i]+=weights.get(f,typical)
    selected=groups[slot%size] if size>1 else files
    subprocess.run(['ccache','--zero-stats'],check=True)
    run(f'part{size}',['tests/run-test','--jobs','4','--keep-going','--durations',out/f'part{size}.jsonl',*selected])
    (out/f'part{size}.cache').write_bytes(subprocess.check_output(['ccache','--print-stats']))
