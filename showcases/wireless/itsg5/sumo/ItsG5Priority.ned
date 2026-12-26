//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.showcases.wireless.itsg5.sumo;

import rodas.applications.its.sumo.CorridorPriorityApp;
import rodas.node.its.ItsStation;
import rodas.applications.its.SignalPriorityService;
import rodas.applications.its.sumo.SumoIntersectionStateProvider;
import rodas.visualizer.canvas.sumo.traffic.SumoTrafficLightCanvasVisualizer;

module SumoPriorityVehicle extends SumoItsVehicle
{
    parameters:
        stationId = this.vehicleId == "emergency" ? 501 : 502 + index;
}

// Two signals share an emergency corridor. Ordinary vehicles cross it at
// right angles and follow SUMO's regular traffic-light model.
network ItsG5Priority extends ItsG5Sumo
{
    parameters:
        bool priorityEnabled = default(true);
        exchangeVisualizer.panelPosition = "220 610";
        @display("bgb=830,710,#edf4f4");
        nodeManager.hostType = "rodas.showcases.wireless.itsg5.sumo.SumoPriorityVehicle";
    submodules:
        priority: CorridorPriorityApp if priorityEnabled {
            emergencyStationId = default(501);
            lightIds = "first second";
            firstStopLineX = 94.4m;
            spacing = 60m;
            roadY = 100m;
            @display("p=65,170;is=vs");
        }
        lightVisualizer: SumoTrafficLightCanvasVisualizer { @display("p=745,245;is=vs"); }
}

module CorridorRoadside extends ItsStation
{
    parameters:
        bool controlEnabled = default(false);
        btp.localPorts = this.controlEnabled ? [2001, 2002, 2003, 2004, 2007] :
            (this.mapemEnabled ? (this.spatemEnabled ? [2001, 2002, 2003, 2004] : [2001, 2002, 2003]) :
            (this.spatemEnabled ? [2001, 2002, 2004] : [2001, 2002]));
    submodules:
        control: SignalPriorityService if controlEnabled {
            stationId = parent.stationId;
            intersection = parent.stationId - 58;
            light = parent.stationId == 100 ? "first" : "second";
        }
    connections:
        control.lowerLayerOut --> btp.upperLayerIn++ if controlEnabled;
        control.lowerLayerIn <-- btp.upperLayerOut++ if controlEnabled;
}

module RequestVehicle extends SumoItsVehicle
{
    parameters:
        stationId = this.vehicleId == "emergency" ? 501 : (this.vehicleId == "side" ? 502 : 503 + index);
        double requestDelay @unit(s) = default(0s);
        bool requester = this.stationId == 501 || this.stationId == 502;
        mapemEnabled = true;
        spatemEnabled = true;
        btp.localPorts = this.requester ? [2001, 2002, 2003, 2004, 2008] : [2001, 2002, 2003, 2004];
    submodules:
        request: SignalPriorityService if requester {
            stationId = parent.stationId;
            arrival = default(parent.stationId == 501 ? 4s : 6s);
        }
    connections:
        request.lowerLayerOut --> { delay = parent.requestDelay; } --> btp.upperLayerIn++ if requester;
        request.lowerLayerIn <-- btp.upperLayerOut++ if requester;
}

network RequestedPriority extends ItsG5Sumo
{
    parameters:
        nodeManager.hostType = "rodas.showcases.wireless.itsg5.sumo.RequestVehicle";
        roadside.controlEnabled = true;
        roadside.mapemEnabled = true;
        roadside.spatemEnabled = true;
    submodules:
        downstream: CorridorRoadside {
            stationId = 101;
            roadsideUnit = true;
            controlEnabled = true;
            mapemEnabled = true;
            spatemEnabled = true;
            eventSource.triggerTime = -1s;
            mobility.initialX = 160m;
            mobility.initialY = 100m;
        }
        provider[2]: SumoIntersectionStateProvider {
            controlled = true;
            utcOriginMilliseconds = 0;
            mapemModule = index == 0 ? "^.roadside.mapem" : "^.downstream.mapem";
            spatemModule = index == 0 ? "^.roadside.spatem" : "^.downstream.spatem";
        }
        lightVisualizer: SumoTrafficLightCanvasVisualizer;
}
