# pq-privacy-pools

This repository estimates what post-quantum versions of three Ethereum privacy protocols, Tornado Cash, RAILGUN and Privacy Pools, would cost. It rebuilds their proof circuits on the [leanPCS](https://github.com/leanEthereum/leanPCS) prototype, a hash-based proof system with a draft EIP, and measures their size and proving time. It changes the RAILGUN and Privacy Pools contracts one step at a time and measures the gas of every step on a local chain, under today's rules (Osaka) and under the rules of the next planned fork (Amsterdam, the execution-layer part of Glamsterdam). It replays 23 real mainnet transactions of the three protocols under both rule sets. Finally, it puts the measured parts into a fee model of the proposed frame transactions (EIP-8141 and related drafts).

"Post-quantum version" means here a design in which every part that rests on elliptic curves or pairings is replaced by a hash-based or lattice-based part. That is a design direction. Nothing in this repository shows that the result is secure against a quantum computer, or secure at all.

This is research code. Criticism is welcome, and the place for it is the [issue tracker](https://github.com/ChinmayGopal931/pq-privacy-pools/issues).

## What is not claimed

- **Nothing here is audited.** Not the circuits, not the contract changes, not the scripts.
- **The prototype's proofs are not zero knowledge.** The leanPCS prototype says so itself, and its proof data exposes values that depend on the private inputs. In the rebuilt RAILGUN circuit those private inputs include the spending key. [`zero-knowledge/`](zero-knowledge/README.md) measures one step toward hiding, a hiding commitment, which is not zero knowledge either, and lists the proofs that are still missing.
- **No post-quantum security is established.** Keccak-256 replaces Poseidon, MiMC and Pedersen without any added domain separation. Three of the six deployed circuit shapes measured need a table of 2^23 rows, which is outside the range of the prototype's security parameters. Those results measure speed and size only.
- **No contract checks the large part of the proof.** A leanPCS proof has a small part, about 273 bytes, that a contract checks, and a large part, about 0.9 MB, that the draft has the protocol check once for a whole block. In [`circuits/`](circuits/README.md) the small part runs in the prototype's modified EVM and Rust checks the large part. In [`contracts/`](contracts/README.md) the proof check is a stub that accepts everything, and its gas is replaced by a placeholder of 16,013 gas measured in [`leanpcs-setup/comparison/`](leanpcs-setup/comparison/README.md).
- **Frame transactions do not exist yet.** Every frame-transaction figure is an estimate from draft EIP texts. No client ran one here.
- **No note encryption is implemented.** The ML-KEM-768 step changes only the size of the bytes a transaction carries. The bytes are random.
- All inputs are synthetic or replayed. The times come from one 16 GB laptop that was short of memory.

## What was measured, and where each result lives

Each folder has a README with its method, its checks and its limits. Every folder but `zero-knowledge/` also has a results file that a script regenerates from the raw records.

| Folder | What it measures | Results | Kind |
|---|---|---|---|
| [`circuits/`](circuits/README.md) | The Tornado Cash withdrawal, the RAILGUN transfer and the Privacy Pools withdrawal, rebuilt on leanPCS at their deployed tree depths: rows, proving time, memory, proof size, the verifier contract's gas, and tests that bad witnesses are refused. | [`results.json`](circuits/results.json), [`rows.csv`](circuits/rows.csv), [`logs/`](circuits/logs) | ran on synthetic inputs |
| [`contracts/`](contracts/README.md) | The RAILGUN and Privacy Pools contracts, changed one step at a time, each step's receipt split into its parts on Anvil 1.10.1 under Osaka and Amsterdam rules; then frame-transaction estimates. Tornado Cash's contracts were not changed. | [`results.json`](contracts/results.json), [`railgun/raw/`](contracts/railgun/raw), [`privacypools/raw/`](contracts/privacypools/raw) | ran on a local chain; the leanPCS check is a placeholder; frame transactions are estimated |
| [`mainnet/`](mainnet/README.md) | 23 mainnet transactions of the three deployed protocols, as mined and replayed under Amsterdam rules, split into intrinsic, verifier, new storage and the rest; then frame-transaction estimates. | [`results.json`](mainnet/results.json), [`raw/`](mainnet/raw) | ran (replays); estimated (frames) |
| [`gas/`](gas/README.md) | The frame-transaction fee model the other folders import, and a baseline: Tint's Groth16 transfer measured on Anvil, under Prague, Osaka and Amsterdam rules ([`gas/glamsterdam/`](gas/glamsterdam/README.md)). | [`estimates.json`](gas/estimates.json), [`aggregated_signature.json`](gas/aggregated_signature.json), [`receipts.jsonl`](gas/receipts.jsonl), [`glamsterdam/summary.json`](gas/glamsterdam/summary.json) | ran (Tint); estimated (model) |
| [`leanpcs-setup/`](leanpcs-setup/README.md) | The patch to leanPCS that everything else builds on, a first experiment with a Tint-style pool spend, and a comparison of four proof runs and 96 circuit sizes. | [`comparison/results.json`](leanpcs-setup/comparison/results.json), [`comparison/rows.csv`](leanpcs-setup/comparison/rows.csv), [`results.json`](leanpcs-setup/results.json) | ran on synthetic inputs |
| [`zero-knowledge/`](zero-knowledge/README.md) | What a hiding commitment would add to one Tint-style payment proof: bytes, prover time, verifier time and table size. | the tables in its README, [`logs/`](zero-knowledge/logs) | ran; the open proof obligations are listed |
| [`recursion/`](recursion/README.md) | The Privacy Pools withdrawal at depths 32 and 32 and the RAILGUN 2x2 and 1x2 transfers on leanPCS's second route, a leanVM proof verified by recursion: calldata, gas, PCS claims, prover memory, and tests that bad inputs are rejected. | [`results.json`](recursion/results.json), [`logs/`](recursion/logs) | ran; every run of the second proof swapped on 16 GB, so its timings are not usable |

Tint, which appears in several folders, is an experimental privacy pool ([Robert-MacWha/tint](https://github.com/Robert-MacWha/tint)). The first experiments used its note format before the three deployed protocols were rebuilt.

## What changes in each protocol

Each row names the change and where to read it. "Circuit" means the rebuilt statement in [`circuits/`](circuits/README.md); "contract" means a step in [`contracts/`](contracts/README.md).

| Part | Tornado Cash | RAILGUN | Privacy Pools |
|---|---|---|---|
| Hashes | Circuit: MiMC and Pedersen become Keccak-256, one call for one call ([table](circuits/README.md#tornado-cash-withdrawal)). The contract's tree was not changed. | Circuit: Poseidon becomes Keccak-256 ([table](circuits/README.md#railgun-transfer)). Contract step 1: the tree and the note commitment hash with Keccak-256 ([patch](contracts/railgun/patches/1-keccak-tree-and-commitments.patch)). | Circuit: Poseidon becomes Keccak-256 ([table](circuits/README.md#privacy-pools-withdrawal)). Contract step 1: the deposit commitment and the lean incremental Merkle tree hash with Keccak-256 ([patch](contracts/privacypools/patches/1-keccak-tree-and-commitments.patch)). |
| Proof check | Groth16 becomes a leanPCS proof. The verifier contract checks the small part in the prototype's EVM; Rust checks the rest ([circuits](circuits/README.md#results)). | The same in the circuit. Contract step 2: the Groth16 check becomes a call to a leanPCS verifier, here a stub with a 16,013-gas placeholder ([patch](contracts/railgun/patches/2-leanpcs-check.patch)). | The same as RAILGUN ([patch](contracts/privacypools/patches/2-leanpcs-check.patch)). |
| Signature inside the circuit | There is none. | The EdDSA signature over BabyJubJub becomes knowledge of a Keccak-256 preimage of the public key. The prover then holds the spending key, so delegated proving and separate signing devices are lost ([discussion](circuits/README.md#the-signature-check)). No contract change. | There is none. Ownership is already knowledge of a hash preimage. |
| Note encryption | Not examined. | Contract step 4: each output carries an ML-KEM-768 ciphertext of 1,088 bytes in place of two Curve25519 keys; the bytes are random ([patch](contracts/railgun/patches/4-ml-kem-note-delivery.patch)). | Does not apply: the protocol publishes no ciphertexts. |
| Nullifiers and roots | Unchanged: the contract keeps its known roots and spent nullifiers. | Contract step 5: roots are published to the EIP-8272 contract and nullifiers become EIP-8250 keyed nonces; the contract side runs only under Amsterdam rules, and the protocol's own charges are estimated ([patch](contracts/railgun/patches/5-recent-roots-and-keyed-nonces.patch)). | The same, with two open design questions about the association-set root and ragequit ([patch](contracts/privacypools/patches/5-recent-roots-and-keyed-nonces.patch), [discussion](contracts/README.md#what-would-still-need-design-or-proof)). |
| Authorization | Frame-transaction estimates for the measured mainnet transactions, and whether each check fits the public mempool's validation budget ([mainnet](mainnet/README.md#frame-transaction-estimates)). | Frame-transaction estimates for a leanSPHINCS wallet that pays, with its signature inside the transaction or aggregated, and for a pool that pays for itself with the proof as authorization ([contracts](contracts/README.md#frame-transactions-estimates)). No contract change. | The same as RAILGUN. |

The full list of what each circuit keeps, replaces or leaves out is in [`circuits/README.md`](circuits/README.md). The checklist of contract changes, with the passage of each EIP it comes from, is in [`contracts/README.md`](contracts/README.md#the-checklist-and-its-sources).

## A few results

Every figure below is in the file named next to it, which its folder's script regenerates.

- **Circuit size.** The Tornado Cash withdrawal at depth 20 has 2,740,446 rows and the RAILGUN transfer with one input and two outputs 2,851,447; both fit a 2^22-row table. RAILGUN with two inputs (5,019,556 rows) and Privacy Pools at its deployed maximum depths of 32 and 32 (8,152,857 rows) need 2^23 rows, outside the prototype's parameters ([`circuits/results.json`](circuits/results.json), [`circuits/rows.csv`](circuits/rows.csv)).
- **Proof.** At 2^22 rows a proof took 5.2 to 5.5 s (medians) on the laptop and its large part is about 913 KB; the verifier contract reads 273 bytes and executes for 15,753 gas (16,013 at 2^23) ([`circuits/README.md`](circuits/README.md#results)).
- **Contracts.** For a RAILGUN transfer with two inputs and two outputs in a pool that has some history, today's version costs 1,133,907 gas under Osaka rules (ran). The estimate for the full post-quantum version, paid by the pool itself in a frame transaction at Amsterdam prices, is 737,296 gas. For a Privacy Pools withdrawal the same two figures are 613,717 and 681,610: Amsterdam's charge for new storage outweighs what the changes save ([`contracts/results.json`](contracts/results.json), `frame_estimates`).
- **Hiding.** The hiding commitment adds exactly 10,872 bytes to a proof of about 914 KB ([`zero-knowledge/README.md`](zero-knowledge/README.md#e-stretch-the-hiding-commitment-prototyped-hiding-commitment-only)).

## How to rerun

Each folder's README has the exact commands. Most folders can be checked in seconds with Python 3.10 or newer and no network: the summary script rebuilds the results file from the raw records, and `diff` should print nothing.

| Folder | Quick check | Full rerun | Time on the laptop used |
|---|---|---|---|
| `leanpcs-setup/comparison/` | `python3 -B summarize.py \| diff -u results.json -` | `build.sh`, then `measure.sh` | Build: a few minutes. The four recorded runs took 8 to 119 s each; the 2^23-row runs swapped heavily on 16 GB ([`results.json`](leanpcs-setup/comparison/results.json)). |
| `circuits/` | `python3 -B summarize.py \| diff -u results.json -` | `build.sh`, the unit tests, `pool_rows`, `measure.sh` | Build from an empty directory: about 3 minutes. Unit tests: about 4 s. Each proof: about 5 s at 2^22 rows, 20 to 25 s at 2^23 rows with about 12 GiB of memory. |
| `contracts/` | `harness/summarize.py WORK_DIR OUT_DIR` rebuilds `results.json` from the raw records, but starts Anvil 1.10.1 for two small measurements | `reproduce.sh` with Foundry 1.10.1 | About 20 minutes from empty directories. |
| `mainnet/` | `python3 -B summarize.py \| diff -u results.json -` | `measure.py` per transaction, with Foundry 1.10.1 and public RPC endpoints | About 2 minutes per transaction. |
| `gas/` | `python3 -B model.py \| diff -u estimates.json -` and the same for `aggregated_signature.py`, `signature_size.py` and `glamsterdam/summarize.py` | `repeat.sh` and `glamsterdam/repeat-forks.sh`, with a checkout of Tint | Not recorded. |
| `zero-knowledge/` | none; the results are logs | `scripts/build_zk.sh`, then the commands in its README | Build: a few minutes. The tamper test: under a second. The rank test at 2^22 rows: about 6 minutes. |
| `recursion/` | `python3 -B summarize.py \| diff -u results.json -` | `reproduce.sh`, with `HEAVY=1` for the whole route | Light steps: about 5 minutes. The whole route needs about 11 GB of memory per run. |

The Rust builds clone leanPCS from GitHub. `LEANPCS_SOURCE` may name a local Git mirror instead. Run one heavy job at a time on a 16 GB machine.

## Licence

The code and data written for this repository are offered under the MIT licence ([`LICENSE-MIT`](LICENSE-MIT)) or the Apache License 2.0 ([`LICENSE-APACHE`](LICENSE-APACHE)), at your option, the same terms as leanPCS.

Some files are derived from other projects or contain fragments of their code, and those parts keep their own terms. In particular, the RAILGUN contract diffs in [`contracts/railgun/patches/`](contracts/railgun/patches/README.md) contain fragments of RAILGUN's code, for which RAILGUN grants no licence. They are shown only so that the changes can be reviewed and are not covered by this repository's licence. [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) lists every such file with its source, its pinned commit and its licence as read from the source repository.
