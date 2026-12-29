# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compile the pinned sensing functions with ns-3 core and a small MAC adapter."""

import argparse
import subprocess
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ns3", type=Path, help="configured ns-3.49 checkout with its core library built")
parser.add_argument("output", type=Path, help="build directory for the isolated executables")
arguments = parser.parse_args()
ns3 = arguments.ns3.resolve()
nr = ns3 / "contrib/nr"
build = arguments.output.resolve()
reference = Path(__file__).resolve().parent
for repo, revision in (
    (ns3, "418210e8914e9f6bcb5cddbcc94a2cecb7853b68"),
    (nr, "d69b728da75e9be36a2f25f9e141106fef78ecf6"),
):
    checked_out = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    if checked_out != revision:
        parser.error(f"{repo} must be at {revision}")
    if subprocess.run(["git", "-C", repo, "diff", "--quiet", "HEAD"], check=False).returncode:
        parser.error(f"{repo} must have unchanged tracked sources")
if not (ns3 / "build/lib/libns3.49-core-debug.so").is_file():
    parser.error(f"Build the ns-3 debug core library in {ns3} first")
(build / "ns3").mkdir(parents=True, exist_ok=True)
sidelink = "model/sidelink/"


def lines(file, first, last):
    source = nr / file
    content = source.read_text().splitlines(keepends=True)
    return f'#line {first} "{source}"\n' + ''.join(content[first - 1:last])


mac = sidelink + 'nr-sl-ue-mac.cc'
mac_header = sidelink + 'nr-sl-ue-mac.h'
(build / 'ns3/nr-sl-ue-mac.h').write_text('''#pragma once
#include "ns3/nr-sl-comm-resource-pool.h"
#include "ns3/nr-sl-phy-mac-common.h"
#include "ns3/object.h"
#include "ns3/traced-callback.h"

class NrSlSensingTestCase;

namespace ns3 {
class NrSlUeMac : public Object
{
public:
    static TypeId GetTypeId();
''' + lines(mac_header, 98, 170) + lines(mac_header, 217, 222) + lines(mac_header, 846, 930) + '''
private:
    friend class ::NrSlSensingTestCase;
    static constexpr uint8_t TPROC0_FROM_TABLE = 255;
    bool m_enableSensing{true};
    bool m_slotIndicationStarted{false};
    uint8_t m_tproc0{TPROC0_FROM_TABLE};
    uint8_t m_t1{2};
    uint16_t m_t2{33};
    uint8_t m_resPercentage{20};
    uint8_t m_minTimeGapProcessing{2};
    TracedCallback<const SensingTraceReport&> m_tracedSensingAlgorithm;
    uint64_t GetImsi() const { return 0; } // Label used only in debug logging.
    uint16_t GetBwpId() const { return UINT16_MAX; } // No PHY attached, as in the native driver.
    uint16_t m_poolId{UINT16_MAX};
    Ptr<const NrSlCommResourcePool> m_slTxPool;
    uint64_t GetPsfchOccasionSlot(const SfnSf& sfn) const;
    void EnableSensing(bool enabled);
    uint8_t GetTproc0() const;
    void SetTproc0(uint8_t tproc0);
    uint8_t GetT1() const;
    void SetT1(uint8_t t1);
    uint8_t GetResourcePercentage() const;
    void SetResourcePercentage(uint8_t percentage);
    bool CheckT1WithinTproc1(const SfnSf& sfn, uint16_t t1Slots) const;
    uint16_t TimeToSlots(const SfnSf& sfn, Time timeVal) const;
''' + lines(mac_header, 738, 746) + lines(mac_header, 772, 778) + '''
};
std::ostream& operator<<(std::ostream& os, const NrSlUeMac::NrSlTransmissionParams& params);
std::ostream& operator<<(std::ostream& os, const NrSlUeMac::SensingTraceReport& report);
} // namespace ns3
''')
(build / 'selector.cc').write_text('''#include "ns3/nr-sl-ue-mac.h"
#include "ns3/boolean.h"
#include "ns3/log.h"
#include "ns3/uinteger.h"
#include <algorithm>
#include <cmath>
#include <set>

namespace ns3 {
NS_LOG_COMPONENT_DEFINE("NrSlUeMac");
NS_OBJECT_ENSURE_REGISTERED(NrSlUeMac);

TypeId NrSlUeMac::GetTypeId()
{
    static TypeId type = TypeId("ns3::NrSlUeMac").SetParent<Object>().AddConstructor<NrSlUeMac>()
''' + ''.join(lines(mac, first, last) for first, last in ((57, 84), (91, 98), (104, 111), (149, 152))) + '''
    ;
    return type;
}
''' + ''.join(lines(mac, first, last) for first, last in ((343, 357), (462, 1063), (1978, 1998), (2057, 2096), (2127, 2139), (2177, 2198))) + '\n} // namespace ns3\n')
(build / 'pool-setup.cc').write_text('''#include "ns3/nr-phy.h"
#include "ns3/nr-sl-ue-rrc.h"
#include "ns3/log.h"
#include <algorithm>

namespace ns3 {
NS_LOG_COMPONENT_DEFINE("NrSlUeRrc");
''' + lines('model/nr-phy.cc', 458, 488) + lines(sidelink + 'nr-sl-ue-rrc.cc', 208, 275)
    + lines('model/nr-control-messages.cc', 318, 337) + '\n} // namespace ns3\n')
trace = 'helper/sidelink/nr-sl-trace-helper'
(build / 'ns3/nr-sl-trace-helper.h').write_text('''#pragma once
#include "ns3/nr-sl-ue-mac.h"
namespace ns3 {
class NrSlTraceHelper
{
public:
''' + lines(trace + '.h', 121, 123) + '''
};
} // namespace ns3
''')
(build / 'trace.cc').write_text('''#include "ns3/nr-sl-trace-helper.h"
#include <set>
#include <tuple>
namespace ns3 {
''' + lines(trace + '.cc', 28, 51) + lines(trace + '.cc', 169, 218) + '\n} // namespace ns3\n')

# Keep upstream tests and most dependency sources as full translation units.
# Only methods with unrelated simulator dependencies are selected by line range.
makefile = r"""CXXFLAGS := -std=c++23 -O0 -g0 -ffunction-sections -fdata-sections -DNS3_ASSERT_ENABLE -DNS3_LOG_ENABLE
CPPFLAGS := -I. -I$(NS3)/build/include
LDFLAGS := -Wl,--gc-sections -Wl,-rpath,$(NS3)/build/lib
LDLIBS := -L$(NS3)/build/lib -lns3.49-core-debug
COMMON := selector.o pool-setup.o nr-sl-preconfiguration-factory.o nr-sl-comm-resource-pool.o nr-sl-rrc-sap.o \
          nr-sl-phy-mac-common.o nr-phy-mac-common.o sfnsf.o
SENSING_TESTS := nr-sl-sensing-test.o nr-sl-sensing-verification-test.o nr-sl-verification-test-utils.o
vpath %.cc $(NR)/model/sidelink $(NR)/model $(NR)/helper/sidelink $(NR)/test/sidelink $(NS3)/utils $(DRIVER)

.PHONY: all
all: candidates test-runner
candidates: candidates.o $(COMMON)
	$(CXX) $(LDFLAGS) -o $@ $^ $(LDLIBS)
test-runner: test-runner.o $(SENSING_TESTS) trace.o $(COMMON)
	$(CXX) $(LDFLAGS) -o $@ $^ $(LDLIBS)
"""
(build / "Makefile").write_text(makefile)
subprocess.run(
    ["make", "-j3", f"NR={nr}", f"NS3={ns3}", f"DRIVER={reference}"], cwd=build, check=True
)
