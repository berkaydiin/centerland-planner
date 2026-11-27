# Centerland Defence Planner

An interactive model of a five-year defence plan for Centerland, built by team Bosphorus Arbitrage for the Economics World Cup 2026 finals case study.

Open it here: https://berkaydiin.github.io/centerland-planner/

You can place systems on the map, change the war risk and play out possible futures, and every number updates as you go. The page is a single file, `index.html`, with no server behind it.

`model.py` and `grid.py` are the Python model described in our appendix, and `grid.csv` is the region table. `python model.py` prints our plan and its totals. It needs the PuLP package.
