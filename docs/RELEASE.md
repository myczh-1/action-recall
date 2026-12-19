# Release checklist

This is an unpublished release candidate. Keep the Git remote and npm namespace unset until the maintainer selects the account and checks name availability.

1. Run `npm ci`, `npm test`, `bun test/v2-smoke.mjs`, and `python3 benchmarks/check.py`.
2. Run `npm pack --dry-run` and inspect the file list. Only the CLI, runtime, license, attribution, manifest and user guides belong in the package. Check for private paths, transcripts and credentials before pushing the repository.
3. Run `npm pack`. Install the archive in an empty trusted project. Test the changed-input example with each supported client. The v2 setup harness is not a full client test.
4. Choose the repository URL, set the package repository field, and check registry ownership of the name. Update both guides if the name changes. If publishing this prerelease, use a non-default distribution tag such as next.
5. Keep the original MIT copyright notice and the benchmark limitations. Do not commit generated snapshots, user memory files or auth configuration.

## Host smoke tests

With the target CLI on PATH, run the following from the source checkout after packaging. Each run creates a fresh directory, installs the archive, configures a local model stub, starts two host processes and checks 7 followed by 14 and a reuse call. Host dependency downloads may require registry access. No model key is needed. The installed package needs Node on PATH.

```sh
python3 test/host-smoke.py pi action-recall-0.1.0-rc.5.tgz
python3 test/host-smoke.py loop action-recall-0.1.0-rc.5.tgz
python3 test/host-smoke.py shop action-recall-0.1.0-rc.5.tgz
python3 test/host-smoke.py opencode action-recall-0.1.0-rc.5.tgz
python3 test/host-smoke.py ocloop action-recall-0.1.0-rc.5.tgz
```

The OpenCode 1.x smoke test covers tool execution and the handoff, not a model's willingness to choose a script. Only the Pi benchmark used live cloud inference.
