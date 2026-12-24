// SPDX-License-Identifier: LGPL-3.0-or-later

#ifndef RODAS_INETFEATURES_H
#define RODAS_INETFEATURES_H

// The pinned framework prepared by _scripts/prepare-inet provides the NGV
// modes, MAC admission hooks and mobility continuity API together. Probes
// include the same headers as libRODAS, even outside the project Makefile.
#if __has_include("inet/physicallayer/wireless/ieee80211/mode/Ieee80211NgvMode.h")
#define RODAS_WITH_INET_EXTENSIONS
#endif

#endif
