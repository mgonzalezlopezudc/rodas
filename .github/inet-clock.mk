# Target only the four clock objects used for FlexRay scheduling in extended
# debug CI. libstdc++ can drop its default bounds checks when optimization
# is enabled, so keep its assertions explicit alongside the INET checks.
rodas_clocks := $O/inet/clock/base/ClockBase.o $O/inet/clock/base/OscillatorBase.o \
$O/inet/clock/base/DriftingOscillatorBase.o $O/inet/clock/model/OscillatorBasedClock.o
$(rodas_clocks): private COPTS += -Og -D_GLIBCXX_ASSERTIONS=1

# Clang cannot load the unoptimized header with the clock objects' macros.
# Include the same header as text for these four objects.
ifeq ($(USE_PRECOMPILED_HEADER),yes)
$(rodas_clocks): private PRECOMPILED_HEADER := inet/common/precompiled.h
endif
