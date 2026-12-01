Fill a 5 by 5 grid with the numbers 1 to 5 so that every row and every column contains each number exactly once. Cells are named by row and column, r1c1 being the top-left cell and r5c5 the bottom-right cell.

Given numbers:

- r4c2 = 2
- r5c5 = 4

Inequalities (the two cells of each line are next to each other, in the same row or the same column; the number in the first cell is smaller than the number in the second):

- r2c1 < r3c1
- r2c4 < r1c4
- r2c5 < r1c5
- r3c1 < r3c2
- r4c4 < r3c4
- r4c5 < r4c4
- r5c3 < r5c2
- r5c4 < r5c5

Find the grid, and check that it is the only one.

Work it out however you like. Your reply must END with one line in exactly this form (the line is read by a program, so keep to the format):

`FINAL: ` followed by the grid as a JSON list of five rows, each a list of five integers, for example `FINAL: [[1,2,3,4,5],[...],...]`
