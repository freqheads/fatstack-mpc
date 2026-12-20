# Second Color investigation checkpoint

All 102 screened candidate models are rejected. This archive records research evidence; the product build does not load these patches.

See [the report](STUDY.md). WORKERS.json attributes all 100 completed tasks. SCREENS.json indexes each complete screen of 90 conditions, its source/result hashes, verdict and source patch. Independent QA reconstructs the comparison checks from retained metric values.

Each patch applies to the exact frozen R3 source SHA `6e66113dfe8f670ca359e5b346189e0b026bf378902e01045fb37e1cae2c8329`. Every patch was git-applied in an isolated temporary directory and reconstructed its screened source hash exactly. Reproduction requires the frozen local baseline, SDK dependencies and input/reference corpus at the study paths in the report. This small archive is not a standalone audio reproduction package.

Full reference audio, commercial binaries, dense buffers and conditional fitted coefficient tuples remain local. Rejected model PCM is not duplicated; complete metrics and raw output hashes remain available locally.
