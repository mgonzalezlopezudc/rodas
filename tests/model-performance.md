# CAN and FlexRay simulation cost

The [CPU profiles](runner-scaling.md) identified frame construction and scheduling as major costs in four simulations. These changes avoid repeated work within one frame or slot.

- The CAN PHY requests the fully stuffed wire image when it computes frame duration. Exact timing shares that image with the PHY. Estimated durations still use the selected formula, and the PHY still receives exact bits for error handling. The encoder handles payload padding and truncation once.
- FlexRay fixes the outgoing frames at static slot start. If both channels have no frame, the controller schedules the slot end directly. A configured null frame still transmits at the action point. Receive handling, clock measurements and the slot end remain active. Event numbers can change because the empty action no longer runs.

## Comparison

Compare published baseline `97af954` and candidate `5723378` on the same GitHub Actions runner per build mode with extended INET. Run the four fixtures concurrently, warm each build once and alternate which build goes first in four pairs. Measure elapsed seconds from the simulator's run marker to its finish marker, summed across runs of each fixture. This excludes compilation and startup. Shared runner load can affect the measurements.
