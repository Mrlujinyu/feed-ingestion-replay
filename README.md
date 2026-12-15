# Feed ingestion replay

Offline reproduction package for "When Successful Reads Fall Behind: Evaluating Budgeted Feed Ingestion". All inputs are synthetic. No external source, database server, service credentials or network access is needed after installing the dependencies. SQLite runs in memory and the delays are simulated event times. The scripts do not measure SQL execution speed.

## Run from the root of a fresh checkout

Use Python 3.12 in a virtual environment. The reference run used Python 3.12.10 with SQLite 3.49.1. The dependencies for numerical summaries and figures are pinned in requirements.txt.

    python -m pip install -r requirements.txt
    python run.py

Allow a few minutes on a CPU. Do not disable Python assertions. This recreates derived CSV files under experiment/ and three measured figures in a local paper/ directory. The last line starts with PASS after the checks. The repository contains the archived input and derived data, so running the analysis alone is also possible. The paper, its schematic illustration, and the original monitoring application are not needed.

## What to compare

- Figure 1 is a conceptual timeline. The sixth source (zero-based ID 5) starts at 12 seconds. With a 45-second period it fails at 57, 102 and 147 seconds under renewal. The guard policy reads at 157 after one failure. See the single-workload means for burst_429, budget 240.
- Table 1 uses rates, probs, low and high from experiment/replay.py. events.csv materializes every generated trace. The replay regenerates the traces from seeds using the same generator, rather than parsing this export. The burst and burst_429 workloads share arrivals.
- Tables 2, 3 and 5 use experiment/results.csv. For the additional seeds choose original=False and scenario=all. The B column gives the cap. Each mean is over 50 seeds with three equally weighted scenarios. For Figure 2 select burst_429 and the default cap of 240. For Figure 3 use all three scenarios. experiment/figures.py generates gaps.pdf and tradeoff.pdf.
- Table 4 uses sensitivity_means.csv. limit 0 means the burst source and 5 the quiet source. renew=True means failure extends the waiting period. Of the 800 evaluations, 200 repeat a main condition.
- Table 6 and Figure 4 use page_means.csv and page_plot.py. For Table 6 select cap=4. In the paging files cap denotes rows per page with -1 for unlimited. ttl is retention in seconds, with 1800 spanning the run. The request cap stays at 240. page_contrasts.csv reports paired differences A minus B and 95% bootstrap intervals for 50 matched seeds. The figure is pages.pdf.
- The files original.csv, runs.csv, sensitivity.csv and page_runs.csv contain 150 archived pairs, 4800 main runs, 800 sensitivity evaluations and 3000 database replays. Only original.csv is needed as input. The other files are generated. Checks compare 300 original policy records and 200 unrestricted full-retention SQL runs to their respective controls.

## Field guide

The names fixed, guard, adaptive and static denote Equal, Equal + wait, Adaptive and Rate prior. cold, noY, noAge and noMix are the four ablations. Seeds 1 through 50 reproduce the archived grid, seeds 51 through 100 supply the additional grid. Paired bootstrap resampling uses seed 2026 and 10000 draws. Intervals describe simulation variability.

Legacy columns named leaks and leaks_discovered count synthetic binary marks and retrieved marks. coverage is the percentage retrieved by the end of the window. recall30 through recall90 use a common cohort arriving through second 1710 inclusive and count processing delay. p95_latency_s uses retrieved marks only. max_unchecked_gap_s measures attempts, rounded to tenths, and success_gap uses successful reads. partial_pct is the percentage of successes that leave visible unread rows. expired and pending count unread marks outside and inside the retention window at the endpoint.

## Individual steps

Run experiment/replay.py then experiment/analyze.py for the main grid. Run experiment/pages.py then experiment/page_plot.py for the SQL grid. Use run.py to create the output directory, generate both grids, export traces and run the complete checks. Figures may differ in font metrics across systems. All tables report rounded values.
