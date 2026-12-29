# SOME/IP-TP comparison with Scapy 2.6.1

On 29 December 2026, an in-memory wire comparison at RODAS commit `6a308f8df5d9111cd8359f1b9c0af6fa93efc21c` and again with the [review 24 changes](../black-box/24/README.md) found that Scapy's SOME/IP packet encoder and parser agree byte for byte with the default RODAS `Frame::segment()` output for one 3,001-byte response. RODAS `Assembler` reconstructed the original from independently encoded Scapy packets. The comparison exercises the codec and assembler in memory.

The payload is `byte[i] = (37*i + 11) mod 256`. The service, method, client, session, response type and return code are `1234`, `4567`, `2345`, `6789`, `80` and `03` in hexadecimal. Both encoders produced the same three complete SOME/IP messages, with byte offsets 0, 1392 and 2784, data lengths 1392, 1392 and 217, and more flags 1, 1 and 0. Scapy parsed each RODAS message with those fields and the expected payload. The RODAS assembler produced the exact original unsegmented message from the three independently constructed Scapy messages. Removing the final segment or removing the middle segment yielded no assembled message.

Scapy's own `fragment()` helper did **not** interoperate on this vector. Its decoded offsets were 0, 80 and 176, and the RODAS assembler delivered no message. The helper adds `i * fragsize // 16` to Scapy's offset field, which is itself scaled in units of 16 bytes. This observation is specific to the tested Scapy version and vector. The successful encoder comparison explicitly supplies offsets in bytes and does not use `fragment()`. No independent Scapy reassembly was exercised.

The peer was [Scapy 2.6.1](https://github.com/secdev/scapy/tree/v2.6.1), installed from its PyPI distribution. The file `scapy/contrib/automotive/someip.py` had SHA-256 `a09b9d1af938943b97ee3d7609a2b48ebafbf451a9d296a16a6d0148b9458064`. The run used Python 3.14.4 and g++ 15.2.0. No UDP sockets, timing, retransmission, timeout, other message types, concurrent sessions or other payload sizes were tested. The missing-piece controls establish only that those inputs produced no output. They do not prove all rejection behavior. No production defaults were changed.

## Reproduction

Run from the repository root at the stated commit. The scratch directory is ignored. Save the two listings below as `out/tp-peer/peer.cc` and `out/tp-peer/check.py`, respectively, then run the commands below.

```sh
mkdir -p out/tp-peer
python3 -m pip install --target out/tp-peer/vendor scapy==2.6.1
g++ -std=c++17 -Isrc out/tp-peer/peer.cc src/rodas/applications/someip/SomeIpTransport.cc -o out/tp-peer/peer
out/tp-peer/peer emit > out/tp-peer/rodas.hex
python3 out/tp-peer/check.py
```

The comparison produced the following output.

```text
Scapy parses RODAS and independent Scapy bytes match: [(0, 1, 1392), (1392, 1, 1392), (2784, 0, 217)]
RODAS assembles Scapy wire; missing final and middle produce no output
Scapy fragment() offsets and lengths: [(0, 1392), (80, 1392), (176, 217)]
RODAS output for Scapy fragment(): 0
```

`peer.cc`:

```cpp
#include "rodas/applications/someip/SomeIpTransport.h"
#include <iostream>
#include <iomanip>
#include <string>
using namespace inet::someip;
static void print(const Bytes& b) { for (auto v:b) std::cout << std::hex << std::setfill('0') << std::setw(2) << unsigned(v); std::cout << '\n'; }
static Bytes unhex(const std::string& s) { Bytes b; for(size_t i=0;i<s.size();i+=2) b.push_back(std::stoul(s.substr(i,2),nullptr,16)); return b; }
int main(int argc,char** argv) {
 if(argc>1 && std::string(argv[1])=="emit") { Frame f{0x1234,0x4567,0x2345,0x6789,0x80,3,{}}; for(int i=0;i<3001;i++) f.payload.push_back((i*37+11)%256); for(auto& x:f.segment()) print(x.encode()); }
 else { Assembler a(0x1234,0x4567,0x80); std::string s; while(std::getline(std::cin,s)) { try { auto r=a.accept(0x01020304,12345,Frame::decode(unhex(s)),0); if(r) print(r->encode()); } catch(const std::exception& e){ std::cerr << e.what() << '\n'; return 1; } } }
}
```

`check.py`:

```python
import subprocess, sys
sys.path.insert(0, 'out/tp-peer/vendor')
import scapy
from scapy.contrib.automotive.someip import SOMEIP
from scapy.packet import Raw
payload = bytes((i*37+11)%256 for i in range(3001))
def packet(offset, data, more):
    return SOMEIP(srv_id=0x1234, sub_id=0x4567, client_id=0x2345, session_id=0x6789, msg_type=0xa0, retcode=3, offset=offset, more_seg=more, len=12+len(data))/Raw(data)
wire = [bytes(packet(i, payload[i:i+1392], int(i+1392<len(payload)))) for i in range(0,len(payload),1392)]
rodas = [bytes.fromhex(line) for line in open('out/tp-peer/rodas.hex')]
assert wire == rodas
for i,b in enumerate(rodas):
    p=SOMEIP(b)
    assert (p.srv_id,p.sub_id,p.client_id,p.session_id,p.msg_type,p.retcode,p.offset,p.more_seg)==(0x1234,0x4567,0x2345,0x6789,0xa0,3,i*1392,int(i<2))
    assert bytes(p.data[0]) == payload[i*1392:(i+1)*1392]
print('Scapy parses RODAS and independent Scapy bytes match:', [(SOMEIP(x).offset, SOMEIP(x).more_seg, len(x)-20) for x in wire])
def receive(pieces):
    result=subprocess.run(['out/tp-peer/peer'], input=''.join(x.hex()+'\n' for x in pieces), text=True, capture_output=True, check=True).stdout.splitlines()
    return [bytes.fromhex(x) for x in result]
expected=bytes(SOMEIP(srv_id=0x1234,sub_id=0x4567,client_id=0x2345,session_id=0x6789,msg_type=0x80,retcode=3,len=8+len(payload))/Raw(payload))
assert receive(wire)==[expected]
assert receive(wire[:-1])==[]
assert receive([wire[0],wire[2]])==[]
print('RODAS assembles Scapy wire; missing final and middle produce no output')
p=SOMEIP(srv_id=0x1234,sub_id=0x4567,client_id=0x2345,session_id=0x6789,msg_type=0xa0,retcode=3)/Raw(payload)
frags=[bytes(x) for x in p.fragment()]
print('Scapy fragment() offsets and lengths:',[(SOMEIP(x).offset,len(x)-20) for x in frags])
print('RODAS output for Scapy fragment():',len(receive(frags)))
```
