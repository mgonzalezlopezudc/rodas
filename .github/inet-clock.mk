# The extended debug suite spends most of its FlexRay canvas time scheduling
# oscillator events. Keep debug checks and symbols in these hot clock methods.
$O/inet/clock/base/ClockBase.o $O/inet/clock/base/OscillatorBase.o \
$O/inet/clock/base/DriftingOscillatorBase.o $O/inet/clock/model/OscillatorBasedClock.o: private COPTS += -Og -D_GLIBCXX_ASSERTIONS=1
