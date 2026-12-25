//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.linklayer.ieee80211;
import inet.linklayer.ieee80211.Ieee80211Interface;

import rodas.linklayer.ieee80211.itsg5.ItsG5LocalBusyRatio;
import rodas.linklayer.ieee80211.itsg5.ItsG5Dcc;
import rodas.linklayer.ieee80211.itsg5.ItsG5RadioEnvironmentMeasurement;

//
// ETSI EN 303 797 V2.1.1 ITS-G5 wireless network interface on a fixed 10 MHz channel.
//
// Extends ~Ieee80211Interface for operation outside the context of a BSS (OCB)
// in the 5.9 GHz band using ~Ieee80211MgmtOcb (with no management agent) and
// ~Ieee80211ScalarRadio configured for a 10 MHz channel. Use with a compatible
// scalar IEEE 802.11 radio medium such as ~Ieee80211ScalarRadioMedium.
//
// RODAS with the extended INET build supports profile 1 (IEEE 802.11p) and profile 2
// (IEEE 802.11bd NGV). HCF submits projected exchanges to ~ItsG5Dcc.
//
// RODAS with stock INET 4.8 supports profile 1 only. Its compatibility module ~ItsG5Hcf
// observes the DCC off-time without reserving the projected exchange airtime.
//
// @see ~ItsG5Dcc, ~ItsG5Llc, ~ItsG5Mac, ~ItsG5LocalBusyRatio, ~ItsG5RadioEnvironmentMeasurement, ~ItsStation
//
module ItsG5Interface extends Ieee80211Interface
{
    parameters:
        int profile = default(1); // ETSI ITS-G5 access profile: 1 for IEEE 802.11p or 2 for IEEE 802.11bd NGV.
        int channelNumber = default(4); // Fixed channel index within the 5.9 GHz band (index 4 is centered at 5.900 GHz).
        bool dccEnabled = default(true); // Enables the ~ItsG5Dcc transmit admission gate when true.
        // Only the stock build registers the ItsG5Hcf adapter. Keep mode p
        // there so initialization can diagnose an unsupported profile 2.
        opMode = this.profile == 2 && firstAvailable("ItsG5Hcf", "Hcf") == "Hcf" ? "bd" : "p";
        bitrate = default(this.profile == 1 ? 6Mbps : 6.5Mbps); // Default data bitrate for the selected access profile.
        mgmt.typename = "Ieee80211MgmtOcb";
        agent.typename = "";
        llc.typename = this.profile == 1 ? "Ieee80211LlcLpd" : "ItsG5Llc";
        mac.typename = this.profile == 1 ? "Ieee80211Mac" : "ItsG5Mac";
        mac.modeSet = this.opMode;
        mac.qosStation = true;
        mac.hcf.typename = firstAvailable("ItsG5Hcf", "Hcf");
        mac.hcf.rateSelection.typename = this.profile == 1 ? "QosRateSelection" : "ItsG5RateSelection";
        mac.hcf.isBlockAckSupported = false;
        mac.hcf.dataAdmissionModule = this.dccEnabled ? absPath(".dcc") : "";
        mac.hcf.originatorMacDataService.msduAggregationPolicy.typename = "";
        mac.hcf.originatorMacDataService.mpduAggregationPolicy.typename = "";
        mac.hcf.originatorMacDataService.fragmentationPolicy.typename = "";
        radio.typename = "Ieee80211ScalarRadio";
        radio.bandName = "5.9 GHz";
        radio.channelNumber = this.channelNumber;
        radio.transmitter.analogModel.typename = "ItsG5ScalarTransmitterAnalogModel";
        radio.receiver.bandwidth = 10MHz;
        @class(ItsG5Interface);
        @display("bgb=785,550,#f4f7fa,#b8c5d0,1");
    submodules:
        localBusyRatio: ItsG5LocalBusyRatio if profile == 1 {
            parameters:
                radioModule = "^.radio";
                @display("p=500,380");
        }
        radioEnvironmentMeasurement: ItsG5RadioEnvironmentMeasurement if profile == 2 {
            parameters:
                radioModule = "^.radio";
                @display("p=585,475");
        }
        dcc: ItsG5Dcc if dccEnabled {
            parameters:
                radioModule = "^.radio";
                localBusyRatioModule = parent.profile == 1 ? "^.localBusyRatio" : "^.radioEnvironmentMeasurement";
                @display("p=700,380");
        }
}
