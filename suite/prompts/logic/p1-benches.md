Five researchers each work at their own bench in a row of five benches, numbered 1 to 5 from left to right. Each researcher uses a different instrument and is handling a different sample.

Researchers: Ines, Joao, Kenji, Lara, Marek.
Instruments: spectrometer, centrifuge, microscope, sequencer, autoclave.
Samples: basalt, plasma, resin, lichen, brine.

Clues:

1. Marek is at bench 5.
2. The centrifuge and Ines are exactly two benches apart (either order).
3. The basalt sample is at the bench immediately to the left of Joao (bench number one lower).
4. Ines and Marek are exactly two benches apart (either order).
5. Joao is at a bench somewhere to the left of the lichen sample (lower number, not necessarily next to it).
6. Lara is at the bench immediately to the left of the microscope (bench number one lower).
7. The sequencer is at the bench immediately to the left of the spectrometer (bench number one lower).
8. Joao and the resin sample are at the same bench.
9. The brine sample is at a bench somewhere to the left of the plasma sample (lower number, not necessarily next to it).
10. The autoclave is at a bench somewhere to the left of the spectrometer (lower number, not necessarily next to it).
11. The spectrometer and the lichen sample are exactly two benches apart (either order).

Determine which researcher, instrument and sample is at each bench, and check that no other arrangement fits the clues.

Work it out however you like. Your reply must END with one line in exactly this form (the line is read by a program, so keep to the format):

`FINAL: ` followed by a JSON object with the key "1" to "5" for the benches, each holding a list of three strings [researcher, instrument, sample] using the exact words above (instrument and sample without 'the'/'sample'), for example `FINAL: {"1": ["Ines", "autoclave", "resin"], "2": [...], ...}`
