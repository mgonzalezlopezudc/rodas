MODE ?= release
INET_ROOT ?= $(abspath ../inet)
LIBRARY = RODAS
OPTIONS = --deep --make-so -o $(LIBRARY) -O out -pRODAS -DINET_IMPORT -I. \
          -I"$(INET_ROOT)/src" -L"$(INET_ROOT)/src" '-lINET$$(D)' \
          -DINET_WITH_CAN -DINET_WITH_FLEXRAY -ltracicpp -lsumocpp

ifeq ($(shell grep -c '^\#define INET_WITH_VISUALIZATIONOSG' "$(INET_ROOT)/src/inet/features.h" 2>/dev/null),0)
OPTIONS += -X rodas/visualizer/osg
else
OPTIONS += -losg -losgDB -losgText
endif

# The extended framework owns these types and their OMNeT++ registrations.
ifneq ($(wildcard $(INET_ROOT)/src/inet/physicallayer/wireless/ieee80211/mode/Ieee80211NgvMode.h),)
LIBRARY = RODAS_ext
OPTIONS += -X rodas/linklayer/common -X rodas/linklayer/ieee80211/mac/contract \
           -X rodas/physicallayer/wireless/ieee80211/mode
endif

# opp_makemake inserts -K settings before it records the compiler options.
# Changing the build style therefore invalidates the affected objects.
ifeq ($(RODAS_BUILD),portable)
RODAS_CACHE_OPTIONS = -K 'export CCACHE_BASEDIR := $(CURDIR)' \
                      -K 'override CFLAGS_EXTRA += -fdebug-prefix-map=$(CURDIR)/=./'
else ifeq ($(RODAS_BUILD),pch)
# Defer $O until OMNeT++ has selected the mode, even for CFLAGS_EXTRA:=...
OPTIONS += -K 'RODAS_EXTRA := $$(CFLAGS_EXTRA)' \
           -K 'override CFLAGS_EXTRA = $$(RODAS_EXTRA) -include-pch $$O/omnetpp.pch' \
           -K 'PCH_HEADER := $(INET_ROOT)/src/inet/common/precompiled.h' -i pch.mk
else ifneq ($(RODAS_BUILD),)
$(error RODAS_BUILD must be portable, pch or empty)
endif

.PHONY: all makefiles clean check check-python check-focused
all: makefiles
	$(MAKE) -C src MODE=$(MODE)

makefiles:
	@test -f "$(INET_ROOT)/src/inet/features.h" || { echo "Set INET_ROOT to a built INET checkout"; exit 1; }
	cd src && opp_makemake -f $(OPTIONS) $(RODAS_CACHE_OPTIONS)

clean:
	$(MAKE) -C src MODE=$(MODE) clean

check: all check-python
	python3 -m unittest discover -s tests/misc/featurestate
	INET_ROOT="$(INET_ROOT)" MODE="$(MODE)" tests/smoke

check-python:
	python3 tests/quality/report.py
	PYTHONPATH="$(CURDIR)/python" python3 -m unittest discover -s python/rodas/automotive
	PYTHONPATH="$(CURDIR)/python" python3 -m unittest discover -s examples/automotive/platform
	python3 -m unittest discover -s showcases/flexray/tests
	python3 -m unittest discover -s showcases/wireless/itsg5/replay
	python3 -m unittest discover -s tests/misc/automotive
	python3 -m unittest discover -s tests/misc/cellular
	python3 -m unittest discover -s tests/misc/sumo -p test_buildings.py
	python3 -m unittest discover -s tests/runner

JOBS ?= 1
# Keep the normal NED path unless the caller requests the CI shortcuts.
ifeq ($(FAST),1)
FOCUSED_RUNNER = OMNETPP_NED_PACKAGE_EXCLUSIONS="$${OMNETPP_NED_PACKAGE_EXCLUSIONS:+$$OMNETPP_NED_PACKAGE_EXCLUSIONS;}inet.examples;inet.showcases;inet.tutorials" \
                 tests/run-extended --wired-ned --reuse-probe-rules --reuse-launcher --jobs $(JOBS) --batch-generate
else
FOCUSED_RUNNER = tests/run-test --jobs $(JOBS)
endif
check-focused:
	INET_ROOT="$(INET_ROOT)" MODE="$(MODE)" $(FOCUSED_RUNNER) \
	    tests/unit/BrakeCommand_1.test tests/module/FlexRayBufferRecording_1.test \
	    tests/protocol/can/Iso11898AcceptanceFilter.test tests/protocol/lin/LinUnconditional.test \
	    tests/protocol/wifi/itsg5/ItsG5Profile1.test

.PHONY: docs
docs:
	INET_ROOT="$(INET_ROOT)" python3 doc/build.py

.PHONY: preview-assets
preview-assets:
	@test -f doc/_build/preview/html/index.html || { echo "Run python doc/build.py --preview first"; exit 1; }
	cp doc/_static/rodas-*.css doc/_static/rodas-*.js doc/_build/preview/html/_static/

# The UDP adapters depend only on RODAS and INET. Simu5G supplies the
# cellular modules at run time, so the normal build has no Simu5G dependency.
.PHONY: simu5g
simu5g: all
	cd integrations/simu5g/src && opp_makemake -f --deep --make-so -O out -o $(LIBRARY)_5G $(RODAS_CACHE_OPTIONS) \
	    -DINET_IMPORT -I"$(INET_ROOT)/src" -I"$(CURDIR)/src" \
	    -L"$(INET_ROOT)/src" '-lINET$$(D)' -L"$(CURDIR)/src" '-l$(LIBRARY)$$(D)'
	$(MAKE) -C integrations/simu5g/src MODE=$(MODE)
