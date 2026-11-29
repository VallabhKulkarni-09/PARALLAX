# Observer-node sensitivity

Observer: synthetic circular, 814 km / 98.65°. Targets: 800 km, three per set. Each column is one observer RAAN; the target set is held fixed. `max_corr` is reported.

Search window: 10 days.

| target set | node 0° | node 30° | node 60° | node 90° | node 120° | node 150° | median | range |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.9993 | 0.9987 | 0.9944 | 0.7517 | 0.9867 | 0.7623 | 0.9906 | 0.7517–0.9993 |
| 98.6 / 85 / 70 | 0.3905 | 0.3576 | 0.4001 | 0.2921 | 0.1454 | 0.4161 | 0.3740 | 0.1454–0.4161 |
| 98.6 / 70 / 50 | 0.3841 | 0.4724 | 0.2660 | 0.1147 | 0.3701 | 0.2714 | 0.3207 | 0.1147–0.4724 |
| 98.6 / 60 / 20 | 0.1464 | 0.2895 | 0.0587 | 0.1106 | 0.1839 | 0.1524 | 0.1494 | 0.0587–0.2895 |
| mixed 49.8/70/98.6 | 0.4039 | 0.2757 | 0.4628 | 0.0420 | 0.3005 | 0.3230 | 0.3118 | 0.0420–0.4628 |

Reading: under first-N pass sampling the synthetic inclination ordering appears to survive the node sweep — the all-polar set stays effectively degenerate or marginal at every node, while the sets with inclination diversity do not — but the absolute value moves by a factor of a few with the observer's node. A single RAAN-0 run is one sample, not the worst or typical case.

Caveat: both the ordering and the level are first-N sampling artifacts. Under spread pass sampling the ordering disappears even for the synthetic observer, and a real CryoSat-2 observer is flat at 0.32-0.37 across all sets. See `real_observer_cryosat2.md` and the pass-sampling control in `phase1_report.md`. Do not cite the synthetic ordering as an established design rule.
