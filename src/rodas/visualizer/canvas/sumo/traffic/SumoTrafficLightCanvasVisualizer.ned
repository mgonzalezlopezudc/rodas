//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.visualizer.canvas.sumo.traffic;

import inet.visualizer.base.VisualizerBase;

//
// Shows which movements a traffic signal permits in the current SUMO step.
//
// A movement connects an incoming lane to an outgoing lane. The `linkIndex`
// of its `<connection>` in `roadNetwork` selects a character in the
// controller's state string. Include that controller in `trafficLightIds`
// on ~SumoScenarioManager. The display reads the latest snapshot on refresh.
//
// By default, an arrow shows each movement from the stop line to its exit.
// With `displaySignalHeads`, movements sharing one state on an approach
// can use a three-lamp signal or a pedestrian `WALK`/`WAIT` indicator.
// Separate arrows remain visible when different turns have different states.
// The display reads the controller directly. A vehicle relying on radio
// messages may have older information.
//
// @see ~SumoTrafficLightOsgVisualizer, ~SumoRoadNetworkCanvasVisualizer, ~SumoTrafficCanvasVisualizer
//
simple SumoTrafficLightCanvasVisualizer extends VisualizerBase
{
    parameters:
        bool displaySignals = default(true); // Enables 2D canvas rendering of observed SUMO traffic light signals
        bool displaySignalHeads = default(false); // Renders compact three-lamp or `WALK`/`WAIT` signal heads for single-signal approaches instead of arrows
        string sumoManagerModule = default("^.sumoManager"); // Module path of the coordinating ~SumoScenarioManager
        xml roadNetwork; // Root `<net>` XML element of the SUMO `.net.xml` document defining signalized connections
        double zIndex = default(-4); // Canvas figure Z-index controlling draw order relative to road and vehicle layers
        @class(SumoTrafficLightCanvasVisualizer);
        @display("i=rodas/vis_sumo_canvas");
}
