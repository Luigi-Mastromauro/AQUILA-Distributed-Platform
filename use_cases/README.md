# Aquila use cases (real cluster)

Aquila pool: FPGAs 1-3 and 6-12 (4 and 5 are broken). One configuration per computing domain:

| Configuration | Domain | FPGAs | compute.c | Job input | Expected result |
|---|---|---|---|---|---|
| Matrix-General | General | 1-3 | product of two integers (standard Aquila template) | `general_matrix/params/*.txt` (30 files, `a b`) | sum of the 30 results = 8941046 |
| Sensor-Edge | Edge | 6-8 | mean of the raw readings of a sensor node, aggregated on the board | `edge_sensors/params/*.txt` (24 files, 60 readings each) | see `edge_sensors/EXPECTED.txt` |
| Primes-Reconfigurable | Reconfigurable | 9-12 | primes in `[a, b]` on the ARM CPU; the board carries the configuration's own bitstream (`bitstream/template_top.bit`, built by Aquila with Vivado 2018.3 from `cluster_template`) | `reconfigurable_primes/params/*.txt` (20 ranges of 100000) | sum of the 20 results = 148933 = π(2,000,000) |

All three `compute.c` were cross-compiled with the ARM toolchain (no warnings) and their
`compute()` was checked on the PC against the expected results.

## Run them

1. Power on boards 1-3 and 6-12.
2. GUI → Config → **Deploy** (upload icon) on each configuration, one at a time
   (about 30-40 s per board; the log is under the status badge).
3. Cluster page: the deployed boards turn **Free** (they answer PING).
4. GUI → Jobs → **New Job**: pick the configuration and select all the `.txt` files of its `params/` folder
   (or a zip of the folder). Results and aggregates appear in the Jobs page; compare the *Σ* with the
   expected result above.
