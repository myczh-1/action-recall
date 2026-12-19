# Dependency audit · experiment 49

Real files, controlled prompts. Pi 1.8.0 and GPT-6.3 Astra low. Each isolated workspace contained only unmodified, first-level package manifests from a tagged archive. No builds, installs of target projects, edits or deployment. Three tasks per tag used the same definition of an internal name and counted dependencies only. Each task ran once per arm in a fresh Pi session. Only B retained script memory within a repository. A used pi-repl-mode 0.1.0. B used the local RC Pi sources. A local streaming bridge passed calls to the Responses API. Input and output token records are included, without credentials or personal conversations.

| Order | Source archive | Internal edges | Distinct external names | Max direct dependencies |
|---|---|---:|---:|---:|
|1|[Vue 3.4.38](https://github.com/vuejs/core/tree/v3.4.38/packages)|24|7|9|
|2|[Vue 3.5.13](https://github.com/vuejs/core/tree/v3.5.13/packages)|24|7|9|
|3|[Vue 3.5.17](https://github.com/vuejs/core/tree/v3.5.17/packages)|24|7|9|
|4|[Vite 5.4.14](https://github.com/vitejs/vite/tree/v5.4.14/packages)|0|11|8|
|5|[Vite 6.1.0](https://github.com/vitejs/vite/tree/v6.1.0/packages)|0|11|8|
|6|[Vue 3.2.47](https://github.com/vuejs/core/tree/v3.2.47/packages)|27|10|10|
|7|[Vite 4.5.0](https://github.com/vitejs/vite/tree/v4.5.0/packages)|0|10|7|

First five tags had identical answers within each project. We added two older tags after noticing this and clarified the maximum-count task to include both internal and external dependencies. Five of six additional answers changed. Both arms passed the additional six. The four baseline failures all counted only internal dependencies for the maximum. Differences in wording and independent sampling limit causal conclusions.

A 17/21, B 21/21. Uniform estimates use $8/M input and $40/M output, excluding cache effects, hardware and maintenance. Each arm made 43 API requests. A conservative reservation stopped both arms during zero-based task 17, then both restarted that task. Usage line 35 in each arm is the partial request, charged to that task. Including it saves 11.18% overall and 11.17% on the 17 mutually correct pairs. Counting only completed sessions gives 10.68% and 10.55%. The first six fresh implementations across two workspaces cost 2.00% more. Reuse occurred in 15 subsequent tasks. These are repeated measurements of three metrics, not independent samples of general development work.

From the repository root, run `python3 benchmarks/check.py` to audit scores offline. Optional independent verification with Python 3.11+ uses `python3 benchmarks/fetch.py` then `python3 benchmarks/check.py --snapshots`. The downloader checks the recorded archive hashes and only extracts package manifests. Upstream archive repacking can change hashes. The A/B directories contain generated code for inspection. No audit command runs it. No model calls are needed to check the records.

## Assistant follow-up

The [four-arm assistant experiment](workflows/README.md) compares REPL and ordinary tool calls, each with and without memory. It uses synthetic data, unlike the versioned manifests above. No API credentials are required to audit either study.

[Mixed workspace and input-size replication](repeatability/README.md) includes the no-history control and a second model.

[Pi candidate filtering](tool-filter/README.md) compares RC.3 and RC.4 under the same mixed-workspace design.
