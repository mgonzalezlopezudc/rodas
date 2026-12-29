# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise the bounded PC5 capacity and MCS threshold profile."""
import argparse
from check_sidelink import require, run, select


def main(mode):
    common = ['--*.pool.poolBitmap="1"', '--*.pool.sourcePreference=0',
              '--*.pool.feedbackEnabled=true', '--*.pool.resourceCapacityEnabled=true']
    for mcs, expected_slot, capacity in [(0, None, None), (5, 813, 92), (6, 812, 72)]:
        events = run(mode, 'Pc5', common + [f'--*.pool.dataMcs={mcs}'])
        chosen = select(events, 'selected', tx='source', attempt='0')
        if expected_slot is None:
            require(not chosen and len(select(events, 'drop', tx='source', reason='noCandidate')) == 1, events)
        else:
            require(len(chosen) == 1 and int(chosen[0]['physical']) == expected_slot and
                    int(chosen[0]['capacityBytes']) == capacity, chosen)
            require(len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
        print('PASS capacity', mcs, expected_slot, capacity)
    common = ['--*.pool.poolBitmap="1"', '--*.pool.sourcePreference=0',
              '--*.pool.mcsDecoderEnabled=true', '--*.pool.transmitPowerDbm=-10.2843']
    for mcs, outcomes in [(0, ['1']), (14, ['0', '1'])]:
        events = run(mode, 'Pc5Harq', common + [f'--*.pool.dataMcs={mcs}'])
        received = select(events, 'receive', tx='source', rx='destination')
        require([e['data'] for e in received] == outcomes, received)
        require(all(abs(float(e['sinrDb']) - 6.85088) < .001 for e in received), received)
        require(len(select(events, 'delivered', tx='source', rx='destination')) == 1, events)
        print('PASS decoder', mcs, outcomes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('release', 'debug'), default='release')
    main(parser.parse_args().mode)
