# Before paths cross

Open [the replay](index.html) to compare nine recorded release runs.
The repeated crossing offers legacy, Kalman hold and swept prediction.
The noisy crossing (seed 12) and near-miss route (seeds 12 and 17) pair
Kalman hold with swept prediction. The route name describes the original
unbraked trajectory. On seed 17 the swept controller brakes and the car
makes contact.

Motion comes from SUMO samples interpolated over an illustrated street.
Each panel holds the latest logged prediction and shows its timestamp.
Bars extend between the first and last qualifying samples and may include
gaps. The stopping estimate and margin are model outputs. The displayed
minimum clearance covers the complete run.

Follow the [full study instructions](../../../examples/automotive/prediction/README.md#reproduce-the-study)
to regenerate `data.js` with PyCryptodomeX available. The exporter uses
the resilience checker to parse the recordings and extracts the swept
controller's `Envelope` records.
