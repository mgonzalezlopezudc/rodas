Glossary
========

.. glossary::
   :sorted:

   Action
      One reported event in the warning service. Its action identifier
      combines an originating station and a sequence number so that
      updates and cancellation refer to the same event. See
      :doc:`/design-guide/ch-cooperation`.

   Actuator
      A device that turns a command into a physical change. In the
      :doc:`braking example </users-guide/ch-automotive-platform>` the
      model requests a speed change from the traffic simulator.

   Age of information
      Observation time minus the generation time of the newest accepted
      update available then. Receiving an older copy cannot make the
      information fresher. See :doc:`/showcases/flexray/workloads/doc/index`.

   Arbitration
      The procedure competing senders use to decide who transmits.
      :doc:`/users-guide/ch-can` explains how each sender monitors the bus.

   CAM
      A Cooperative Awareness Message reports the sending station's state,
      including its position. See :doc:`/showcases/wireless/itsg5/doc/cam`.

   CAN
      Controller Area Network, a shared bus on which frame identifiers
      take part in :term:`arbitration`. See :doc:`/users-guide/ch-can`.

   Clearance
      The distance along the road between the following car's front
      bumper and the preceding car's rear bumper.
      :doc:`/research-guide/ch-distance` distinguishes clearance from travel.

   DENM
      A Decentralized Environmental Notification Message reports, updates
      or ends an event. Use its :term:`action` identifier to follow
      :doc:`one warning </showcases/wireless/itsg5/doc/denm>`.

   ECU
      An electronic control unit, a computer responsible for one or more
      vehicle functions. See :doc:`/design-guide/ch-scheduling`.

   FlexRay
      A vehicle network whose controllers share a repeating communication
      schedule. See :doc:`/users-guide/ch-flexray`.

   Frame
      The unit carried by a link, including the fields needed to carry
      and check the payload. A :doc:`diagnostic transfer
      </showcases/can/isotp/doc/index>` can span several frames.

   Gateway
      A component that transfers selected information between networks.
      Its output may use a different frame format or transmission schedule.
      See :doc:`/design-guide/ch-gateways`.

   ITS-G5
      A radio access technology for intelligent transport systems.
      :doc:`/users-guide/ch-its-g5` traces a warning through the services
      above the radio.

   LIN
      Local Interconnect Network. One controller issues scheduled headers
      that give designated devices a chance to respond. See
      :doc:`/users-guide/ch-lin`.

   Movement
      A path through an intersection from an incoming lane to an outgoing
      lane. :doc:`/design-guide/ch-infrastructure` explains which signal
      indication applies to a vehicle.

   Signal
      A named value, such as wheel speed, encoded in part of a payload.
      See :doc:`/design-guide/ch-signals`. In OMNeT++ an emitted signal
      instead reports an observation to listeners or result recorders.

   Slot
      A scheduled opportunity to transmit. The controller may choose
      the data before transmission begins. See :doc:`/developers-guide/ch-flexray`.

   SOME/IP
      Scalable service-Oriented MiddlewarE over IP. Clients discover
      providers and invoke services on the vehicle network. See
      :doc:`/users-guide/ch-someip`.

   SUMO
      Simulation of Urban MObility, the road traffic simulator that
      supplies vehicle positions and speeds. See :doc:`/users-guide/ch-sumo`.

   Traffic step
      The interval between consecutive road updates. A request can wait
      for submission and then for the first affected snapshot. See
      :doc:`/research-guide/ch-phase`.

   V2X
      Vehicle-to-everything communication between vehicles and other
      participants such as roadside stations. Start with
      :doc:`/users-guide/ch-automotive-overview`.

Return to :doc:`topics` for a route through each technology.
