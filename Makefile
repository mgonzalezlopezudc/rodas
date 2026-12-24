MODE ?= release
INET_ROOT ?= $(abspath ../inet)
OPTIONS = --deep --make-so -o RODAS -O out -pRODAS -DINET_IMPORT -I. \
          -I"$(INET_ROOT)/src" -L"$(INET_ROOT)/src" '-lINET$$(D)' \
          -DINET_WITH_CAN -DINET_WITH_FLEXRAY -ltracicpp -lsumocpp

ifeq ($(shell grep -c '^\#define INET_WITH_VISUALIZATIONOSG' "$(INET_ROOT)/src/inet/features.h" 2>/dev/null),0)
OPTIONS += -X rodas/visualizer/osg
endif

.PHONY: all makefiles clean check
all: makefiles
	$(MAKE) -C src MODE=$(MODE)

makefiles:
	@test -f "$(INET_ROOT)/src/inet/features.h" || { echo "Set INET_ROOT to a built INET checkout"; exit 1; }
	cd src && opp_makemake -f $(OPTIONS)

clean:
	$(MAKE) -C src MODE=$(MODE) clean

check: all
	PYTHONPATH="$(CURDIR)/python" python3 -m unittest discover -s python/rodas/automotive
	PYTHONPATH="$(CURDIR)/python" python3 -m unittest discover -s examples/automotive/platform
	python3 -m unittest discover -s showcases/flexray/tests
	python3 -m unittest discover -s showcases/wireless/itsg5/replay
	python3 -m unittest discover -s tests/misc/sumo -p test_buildings.py
	INET_ROOT="$(INET_ROOT)" MODE="$(MODE)" tests/smoke
