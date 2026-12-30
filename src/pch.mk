.DEFAULT_GOAL := all

ifneq ($(TOOLCHAIN_NAME),clang)
$(error RODAS_BUILD=pch requires Clang)
endif

# Clang validates the PCH against the local toolchain and headers. Keep
# these builds independent of ccache's optional PCH settings.
export CCACHE_DISABLE := 1
$(OBJS): $O/omnetpp.pch
$O/omnetpp.pch: $(PCH_HEADER) $(COPTS_FILE) $(CONFIGFILE) pch.mk
	@echo Precompiling OMNeT++ headers
	$(Q)$(CXX) $(CXXFLAGS) $(filter-out -include-pch $@ -MMD,$(COPTS)) -MD -x c++-header -o $@ $<

-include $O/omnetpp.pch.d
