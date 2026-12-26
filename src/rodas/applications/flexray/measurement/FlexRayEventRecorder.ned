//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.flexray.measurement;

import inet.common.SimpleModule;

//
// Records the events needed to follow a FlexRay update from its application
// buffer to the wire and the receiving host.
//
// With `enabled = true`, the recorder subscribes to the selected applications,
// controllers, physical layers (`wireSources`) and frame rejection sources. Set
// `hasStatus = true` on monitored ~FlexRayPhy nodes so the manifest records
// intervals when a node was down.
//
// In `outputDir` look for `outputPrefix` followed by `-application-events.tsv`,
// `-buffer-events.tsv`, `-wire-events.tsv` or `-manifest.json`. Use a new
// prefix or directory for each run. The recorder refuses to overwrite a
// previous trace.
//
// @see ~FlexRayDemoApp, ~FlexRayController, ~FlexRayPhy
//
simple FlexRayEventRecorder extends SimpleModule
{
    parameters:
        bool enabled = default(false); // Enables trace and manifest recording when `true`.
        string outputDir = default("${resultdir}"); // Directory path where TSV traces and the JSON manifest are written (supports OMNeT++ config variables).
        string outputPrefix = default(""); // Non-empty filename prefix prepended to all generated trace and manifest files when `enabled` is `true`.
        string applicationSources = default(""); // Space-separated module paths emitting `applicationEvent` signals (typically ~FlexRayDemoApp).
        string bufferSources = default(""); // Space-separated module paths emitting `bufferEvent` signals (typically ~FlexRayController).
        string wireSources = default(""); // Space-separated ~FlexRayPhy module paths emitting wire reception signals (each containing node requires `hasStatus = true`).
        string rejectionSources = default(""); // Space-separated module paths emitting `frameRejected` signals (typically ~FlexRayController).
        @class(::inet::flexray::FlexRayEventRecorder);
        @display("i=rodas/probe_recorder");
}
