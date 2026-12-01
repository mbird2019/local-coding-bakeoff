On an island every inhabitant is either a knight, who always tells the truth, or a knave, who always lies. Eight inhabitants, A, B, C, D, E, F, G and H, each make one statement:

- A says: "At least one of G and B is a knave."
- B says: "F and A are both knights."
- C says: "E is a knight."
- D says: "F and E are both knights."
- E says: "At least one of D and A is a knave."
- F says: "H and A are different types (one knight, one knave)."
- G says: "Exactly 2 of the eight of us are knaves."
- H says: "E and C are the same type (both knights or both knaves)."

Determine who is a knight and who is a knave, and check that there is exactly one consistent answer.

Work it out however you like. Your reply must END with one line in exactly this form (the line is read by a program, so keep to the format):

`FINAL: ` followed by a JSON object mapping each of the letters A to H to "knight" or "knave", for example `FINAL: {"A": "knight", "B": "knave", ...}`
