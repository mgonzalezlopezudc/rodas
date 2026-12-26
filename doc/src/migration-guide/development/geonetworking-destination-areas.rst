GeoNetworking destination areas
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A car beside the transmitter can hear a hazard warning meant for traffic
farther up the road. Use the destination area to tell GeoNetworking which
stations are inside that stretch of road. Radio range determines which
neighbors can hear each transmission.

In C++, pass a ``GeoNetworkingArea`` in the request or the event for a
Decentralized Environmental Notification Message (DENM). Enter latitude
and longitude in units of 10⁻⁷ degrees. For a circle, put the radius in
``distanceA`` and keep the defaults for shape, ``distanceB = 0`` and
``angle = 0``. On reception, read these fields from ``GeoNetworkingInd``.

In ``DenmEventSource``, enter coordinates in degrees. Existing circular
destinations still use ``radius``. For a rectangle or ellipse, choose
``destinationShape`` and give **half** the long and short dimensions in
``distanceA`` and ``distanceB``. Set ``azimuth`` to the direction of
the long axis, measured clockwise from geographic north.

For example, to cover a straight 220 m stretch of road running east to
west in a strip 30 m wide, center the event at the midpoint. Choose
``"rectangle"``, ``distanceA = 110m``, ``distanceB = 15m`` and
``azimuth = 90deg``. An ellipse with the same dimensions leaves the
corners outside the area. Neither shape follows a bend in the road.

When reading packet headers, look for the shape in the Common Header
subtype. The GeoBroadcast Extended Header carries the dimensions and
``angle`` in whole degrees from 0 to 359. Code that read the former
circle radius field should now read ``distanceA``.
