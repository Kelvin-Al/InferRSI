# EPD cold-serving TPOT verification

The existing case now records P90 TPOT for both cold rounds. The numbers come from the same pinned results file as the original tables. 2E:2PD led by central-window PD completions/s and had lower TTFT and higher TPOT than 1E:3PD under this workload.

Both generators exited zero. The source commit is an ancestor of the head and contains the same case bytes. The targeted suite includes ten skill-index tests. An isolated wheel finds and reads the updated case.

- [Frozen source and values](cold-tpot-source.json)
- [Generator command output and exit codes](generator-checks.json)
- [Current-head validation](validation.json)
- [Baseline comparison](baseline-comparison.json)
