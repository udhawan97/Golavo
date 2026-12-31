# Brighton & Hove Albion and Manchester United, Premier League 2017/18 · Match Debrief

Collected by Wyscout. Luca Pappalardo and Emanuele Massucco (2019),
[Soccer match event dataset, version 5](https://doi.org/10.6084/m9.figshare.c.4415000.v5).
The [events](https://figshare.com/articles/dataset/Events/7770599),
[matches](https://figshare.com/articles/dataset/Matches/7770422),
[players](https://figshare.com/articles/dataset/Players/7765196),
[teams](https://figshare.com/articles/dataset/Teams/7765310) and derived data
are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
No endorsement is implied.

Golavo selected each club’s final six league matches, matched them to the
local directory and grouped passes and shots by player, half and score state.
The 12 team records cover 11 fixtures. Brighton’s home match against Manchester
United on 4 May has a separate record for each side. The 13 May Liverpool
fixture contains Brighton’s counts here. Liverpool’s counts are in its own pack.
The file includes public short names and substitution minutes. It excludes
raw events, player IDs, biographies and exact positions. It is for display
in completed-match debriefs only. It never enters a forecast or a simulation.

Rebuild from the four pinned Figshare files listed in the manifest.
Keep the downloads outside the checkout. Run
`python scripts/build_debrief_research.py INPUT_DIRECTORY --clubs --output /tmp/clubs-2018.json`
and compare that file’s SHA-256 with the manifest before replacing anything.

- Pappalardo et al. (2019), [A public data set of spatio-temporal match events in soccer competitions](https://doi.org/10.1038/s41597-019-0247-7), *Scientific Data* 6, 236.
- Pappalardo et al. (2019), [PlayeRank](https://doi.org/10.1145/3343172), *ACM Transactions on Intelligent Systems and Technology* 10(5), article 59.
