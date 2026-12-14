# The patched leanPCS build, and the first experiment

Every proof in this repository is made with the [leanPCS](https://github.com/leanEthereum/leanPCS) reference prototype, patched as this folder describes. The other folders that build Rust ([`../circuits`](../circuits/README.md) and [`../zero-knowledge`](../zero-knowledge/README.md)) start from the checkout that [`comparison/build.sh`](comparison/build.sh) makes here.

## Files

| Path | What it is |
|---|---|
| [`leanpcs.patch`](leanpcs.patch) | A diff against leanPCS. It registers the Tint-style circuit module and its benchmark, adds [skew-mmr](https://github.com/Robert-MacWha/skew-mmr/tree/828dacc363dd1d9126c7b0f0c70217fc7ecaff9a) as a Rust dependency, and raises the prototype's size limit from 2^22 to 2^23 rows: `MAX_LOG_ROWS` 22 to 23, `MAX_VARIABLES` 28 to 29, and one more entry in the vendored WHIR verifier's table of query counts, for 29 variables. The comments in the patch say where that entry comes from and that the certified parameters stop at 28 variables, so a 2^23-row proof is a performance measurement and not a security claim. |
| [`overlay/`](overlay) | New files copied into the checkout: the Tint-style spend circuit with Keccak-256 in place of Poseidon2 ([`tint.rs`](overlay/crates/membership/quotient/src/tint.rs)), its prover benchmark ([`tint_spend.rs`](overlay/crates/membership/quotient/benches/tint_spend.rs)), a gas test of the generated verifier ([`tint_gas.rs`](overlay/crates/membership/evm/tests/tint_gas.rs)) and an end-to-end pool test ([`tint_pool.rs`](overlay/crates/membership/evm/tests/tint_pool.rs)). |
| [`pool/`](pool) | A minimal Keccak-note pool in Solidity ([`TintLean.sol`](pool/src/TintLean.sol)) and a test token, which `tint_pool.rs` runs on the prototype's EVM. It is not Tint's contract. It imports `SkewMmrWithHistory` from skew-mmr. |
| [`run.sh`](run.sh) | Runs the first experiment, described below. |
| [`results.json`](results.json) and [`charts.py`](charts.py) | The summary figures of the first experiment, each with its source, and the script that draws two charts from them. |
| [`comparison/`](comparison/README.md) | A later and more careful measurement on leanPCS `0539959`: four proof runs with their raw logs and a row count of 96 transfer shapes. Start here to check a number. |

The patch applies to leanPCS at `053995903ac65b735b85cfc891de23bec009efa4`, which `comparison/`, `../circuits` and `../zero-knowledge` use, and at `38432076ad4b8154f427f4e0eb851e8f799d8dc3`, which `run.sh` uses. Both were checked with `git apply --check`.

## The first experiment

[`run.sh`](run.sh) clones leanPCS at `38432076` into the directory it is given, applies the patch, copies the overlay, builds the pool and runs leanPCS's own membership benchmark, the Tint-style circuit's tests, the prover benchmark and gas report for a few shapes, and the end-to-end pool test. Its header comment lists the steps and the shapes.

The statement proven is a Tint-style join-split spend: Tint's note layout, with Keccak-256 where Tint uses Poseidon2, and membership in either a binary Keccak Merkle tree or Tint's own skew Merkle mountain range (the hashed-leaf variant of skew-mmr at `828dacc`). The doc comment at the top of [`tint.rs`](overlay/crates/membership/quotient/src/tint.rs) gives every hash. The circuit does not sign, encrypt or deliver notes.

**What is recorded.** Only the summary figures in [`results.json`](results.json). The raw output of `run.sh` was not kept, so these figures cannot be checked against a log in this repository. The rows marked `measured` were measured with this patch on a 16 GB Apple M1 Pro. The rows marked `reported` are numbers that other projects state in their READMEs, shown for scale. Their sizes, security levels and accounting differ from this work's. The measurements that the rest of the repository builds on were repeated with raw logs in [`comparison/`](comparison/README.md).

### Rerun

You need a Rust toolchain with edition 2024 support, Git, Python 3, Foundry and network access (for leanPCS, Cargo dependencies and skew-mmr). The 2^23-row proofs need about 10 GiB of free memory, as the script's header says. The total running time was not recorded.

```sh
sh run.sh /path/to/an/empty/directory
```

`LEANPCS_SOURCE` may name a local Git mirror of leanPCS, `FORGE` a Foundry binary, and `SHAPES` and `SPLIT_SHAPES` the shapes to prove. With no argument the checkout goes to `target/leanPCS` in this folder. To build the pool alone, clone skew-mmr at the pinned commit into `pool/dependencies/skew-mmr` and run `forge build` in `pool/`. That directory is ignored by Git.

`python3 charts.py [OUTPUT_DIR]` draws the two charts (it needs matplotlib). The default output directory is `img/` in this folder, which Git ignores.
