# Locating the old reference failure

The longer-support failure persists with clipping disabled. In those linear
ablations virtually all residual power lies above 20 kHz. With the nonlinear
clipper, the above-20-kHz fraction ranges approximately 89–93% on the three
strong failing inputs; nonlinear mixing can move differences into lower bands.
Fixing the knee at 0.95 barely changes those scores.

The old Blackman window stretches with support, narrowing its transition band.
Its length sweep therefore changes the target response near Nyquist. This is
not simply increasing the numerical accuracy of an unchanged reference. The
result does not prove every residual is inaudible or that wanted HF loss can be
ignored.

At fixed support 512, increasing factor 16→32 passes four cases; the automated
case still fails the peak gate. All five original-mode outputs reproduced the
inherited implementation word for word before interpreting the ablations.

[Plan](PLAN.json), [source](reference.cpp), [runner](run.py) and
[results](result.json) retain every score and diagnostic fraction. This panel
introduces no candidate change and qualifies no quality reference by itself.
