# A Coruña in 3D media

The images and silent video use Qtenv with OMNeT++ 6.5.0, the extended
INET build, OpenSceneGraph 3.6.5 and embedded SUMO 1.25.0. Use run 0
from `showcases/wireless/itsg5/acoruna3d`. Select the 3D view and keep
the initial camera position. All times below are simulation seconds.

## Stills

Use **Run Until** in **Express** mode. Crop the 3D viewport to remove
the inspector toolbar. Use the same crop for both images in each pair.

| Image | Configuration | Time (s) |
| --- | --- | --- |
| hidden-car | Buildings-3D-Bend | 10.3 |
| hidden-path | Buildings-3D-Bend | 11.6 |
| juana-de-vega | Buildings-3D-Corner | 30.5 |
| two-arcs | Buildings-3D-Both | 32.3 |
| one-arc | Buildings-3D-Both with `'--*.deliveries3d[*].fadeOutTime=200ms'` | 32.3 |

The bend images are frames from the recording. Express mode can stop
at the last event before the requested time. At these pauses the car
can therefore appear one 100 ms SUMO step behind the recorded frame.

## Video

For each shot, advance to the starting time in Express mode. Enable
**Record Video** and continue in **Normal** mode with message animations
disabled and playback speed 3. At 30 frames per second with scene
animation speed 1 this samples one frame per 100 ms of simulation.
Check the Qtenv clock before cropping each sequence.

| Configuration | First Run Until (s) | Second Run Until (s) | Frames used, numbered from zero |
| --- | --- | --- | --- |
| Buildings-3D-Bend | 9.901 | 15.2 | 4–50 |
| Buildings-3D | 15 | 25.1 | 0–94 |
| Buildings-3D-Both | 24.501 | 35.6 | 0–91 |

The title holds frame 63 of the last shot. The film slows the bend and
the turn to half speed and pauses at selected reports. FFmpeg cropped
the recordings, added the text and encoded the result as 1920 × 1080
H.264 at 30 frames per second.

The clock rounds the Qtenv time to tenths of a second. Compute each
cumulative count using the unrounded frame time. Count `camTransmitted`
at `vehicle[0].cam` and `camReceived` at `stop186.cam` and `stop526.cam`.
The vectors use packet size as the value, so count timestamps instead
of summing bytes. To export them from a fresh run, use

```sh
rodas --release -c Buildings-3D -r 0 -u Cmdenv --result-dir=results/film
opp_scavetool export -F CSV-R -T v -f 'module =` "**.cam" AND name =` "cam*:vector(packetBytes)"' \
    -o results/film/cams.csv results/film/*.vec
```

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
Stop coordinates come from Cía. de Tranvías and Concello da Coruña.
The [showcase guide](../index.rst) describes the scenery and its sources.
