# Target only the four clock objects used for FlexRay scheduling in extended
# debug CI. libstdc++ can drop its default bounds checks when optimization
# is enabled, so keep its assertions explicit alongside the INET checks.
$O/inet/clock/base/ClockBase.o $O/inet/clock/base/OscillatorBase.o \
$O/inet/clock/base/DriftingOscillatorBase.o $O/inet/clock/model/OscillatorBasedClock.o: private COPTS += -Og -D_GLIBCXX_ASSERTIONS=1
