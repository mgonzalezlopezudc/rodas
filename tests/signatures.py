from pathlib import Path
import hashlib,sys
for p in sorted(Path(sys.argv[1]).rglob("*.vec")):
    vectors={}
    with p.open() as f:
        for line in f:
            if line.startswith("vector "):
                _,i,name,signal,columns=line.split()[:5]
                vectors[i]=(name,signal,columns,hashlib.sha256())
            elif line[0].isdigit():
                key,*data=line.split()
                name,signal,cols,h=vectors[key]
                h.update((' '.join(data[1:] if cols.startswith('E') else data)+'\n').encode())
    for name,signal,cols,h in sorted(vectors.values(),key=lambda x:x[:3]):
        print(p.name,name,signal,cols,h.hexdigest())
