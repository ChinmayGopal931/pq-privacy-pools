# Third-party material

This repository's own code and data are offered under MIT or Apache-2.0, at your option ([`LICENSE-MIT`](LICENSE-MIT), [`LICENSE-APACHE`](LICENSE-APACHE)). The files below are derived from other projects, contain fragments of their code, or reproduce text or bytecode from them. Those parts keep their own terms. Each licence was read in the source repository at the pinned commit, or in the installed package, on 2026-12-14.

"Read only" means the project was read to write this repository's code or prose, and none of its files or code is copied here.

## Fragments of code without a licence

### RAILGUN contracts

- Source: [Railgun-Privacy/contract](https://github.com/Railgun-Privacy/contract/tree/36bcf5ed7cf94bfafb6e1a303e1832c769c16780) at `36bcf5ed7cf94bfafb6e1a303e1832c769c16780`.
- Licence: **none granted.** `package.json` says `"license": "UNLICENSED"`, 38 of the 39 Solidity files under `contracts/` say `SPDX-License-Identifier: UNLICENSED` (the other is a test stub marked MIT), and the repository has no licence file. Every file the diffs touch is marked `UNLICENSED`.
- Here: [`contracts/railgun/patches/`](contracts/railgun/patches/README.md), six unified diffs.
- **The context lines and the removed lines of these diffs are fragments of RAILGUN's code. They are RAILGUN's, they are shown only so that the changes can be reviewed, and they are not covered by this repository's licence.** Nothing here grants any right to them. The changes themselves are this repository's work to the extent that they are not RAILGUN's code.

### Tint

- Source: Tint, [Robert-MacWha/tint](https://github.com/Robert-MacWha/tint). The measurements use commit `df22f29df014eb61a83634a23de1dc9b3ad78c66` of the fork [ChinmayGopal931/tint](https://github.com/ChinmayGopal931/tint/tree/df22f29df014eb61a83634a23de1dc9b3ad78c66). That commit is upstream `c6e4a3afbbfe4de899d4c939b7643ead92898dbb` plus two commits that move Tint to the hashed-leaf skew-MMR, and the research commits from which this repository was split.
- Licence: **no licence file.** The repository has no `LICENSE` file, no `license` field in any `Cargo.toml`, and no licence statement in its README, both upstream and at the pinned commit. Its 20 Solidity files under `packages/contracts/src` say `SPDX-License-Identifier: MIT`. The two Rust test files that the diffs below touch carry no licence marker.
- What here is Tint's:
  - [`gas/tint.patch`](gas/tint.patch) and [`gas/glamsterdam/tint-fork.patch`](gas/glamsterdam/tint-fork.patch) are diffs against Tint's Rust test files `packages/crates/tint/tests/transfer.rs` and `packages/crates/tint/tests/common/anvil.rs`. **Their context lines and removed lines are fragments of Tint's code**, written mostly by Tint's author. They are shown only so that the changes can be reviewed and are not covered by this repository's licence.
  - [`gas/receipts.jsonl`](gas/receipts.jsonl), the files in [`gas/glamsterdam/`](gas/glamsterdam) and the artifact hashes in [`gas/README.md`](gas/README.md) are measurements of Tint's compiled contracts. No Tint source or bytecode is stored here.
- What follows Tint's design but is not Tint's code: the circuit [`leanpcs-setup/overlay/crates/membership/quotient/src/tint.rs`](leanpcs-setup/overlay/crates/membership/quotient/src/tint.rs) implements Tint's note format and spend statement with Keccak-256 in place of Poseidon2, and the pool [`leanpcs-setup/pool/src/TintLean.sol`](leanpcs-setup/pool/src/TintLean.sol) keeps Tint's accumulator and frontier check. Both were written for this repository. The pool says in its own comment that it is not `Tint.sol`.

## Fragments of code with a licence

### leanPCS, and leanVM inside it

- Source: [leanEthereum/leanPCS](https://github.com/leanEthereum/leanPCS/tree/053995903ac65b735b85cfc891de23bec009efa4) at `053995903ac65b735b85cfc891de23bec009efa4`. [`leanpcs-setup/run.sh`](leanpcs-setup/run.sh) uses the earlier commit `38432076ad4b8154f427f4e0eb851e8f799d8dc3`, which has the same licence files.
- Licence: **MIT or Apache-2.0, at your option.** The repository has `LICENSE-MIT` (Copyright (c) 2026 leanEthereum), `LICENSE-APACHE` and `LICENSE` (Apache License 2.0). The section "Provenance and licensing" of its `AGENTS.md` says the Rust code is derived from leanVM and licensed, like leanVM, under MIT or Apache-2.0. The leanVM code vendored in `crates/vendor/leanvm-c445e3d5` carries the same terms.
- Here:
  - [`leanpcs-setup/leanpcs.patch`](leanpcs-setup/leanpcs.patch), [`circuits/pools.patch`](circuits/pools.patch) and [`zero-knowledge/zk.patch`](zero-knowledge/zk.patch) are diffs against leanPCS. Their context and removed lines are leanPCS code. `leanpcs.patch` changes the vendored leanVM WHIR verifier, and `zk.patch` changes the vendored leanVM `pcs` and `verifier` crates.
  - [`leanpcs-setup/overlay/`](leanpcs-setup/overlay), [`leanpcs-setup/comparison/compare_payments.rs`](leanpcs-setup/comparison/compare_payments.rs), [`leanpcs-setup/comparison/transfer_limits.rs`](leanpcs-setup/comparison/transfer_limits.rs), [`circuits/overlay/`](circuits/overlay) and [`zero-knowledge/src/`](zero-knowledge/src) are new files written on leanPCS's interfaces. Several say in their first lines which leanPCS file they are adapted from (for example `benches/membership.rs`, `src/circuit.rs`, the gas report test, and `hiding::check_uniform` in [`zk_payment.rs`](zero-knowledge/src/quotient/src/zk_payment.rs)).
- This repository's own terms are the same as leanPCS's, so the derived files are offered under MIT or Apache-2.0 at your option, with the leanPCS copyright notice above.

### Privacy Pools

- Source: [0xbow-io/privacy-pools-core](https://github.com/0xbow-io/privacy-pools-core/tree/6f82c0b7ca0e8cfdbcb693cc15af35a457ab978a) at `6f82c0b7ca0e8cfdbcb693cc15af35a457ab978a`.
- Licence: **Apache-2.0** for the repository (`LICENSE`, and `"license": "Apache-2.0"` in its `package.json` files) and for every contract the diffs touch except one (`SPDX-License-Identifier: Apache-2.0` in `PrivacyPool.sol`, `State.sol`, `Entrypoint.sol`, `lib/Constants.sol` and `lib/ProofLib.sol`). The two snarkjs-generated verifiers say `SPDX-License-Identifier: GPL-3.0`.
- Here: [`contracts/privacypools/patches/`](contracts/privacypools/patches), unified diffs against `packages/contracts`. Their context and removed lines are Privacy Pools code under Apache-2.0, and the diffs themselves are the notice of what was changed.
- **One diff touches GPL-3.0 code.** [`measure-groth16-answer-ignored.patch`](contracts/privacypools/patches/measure-groth16-answer-ignored.patch) changes `src/contracts/verifiers/WithdrawalVerifier.sol`, a generated verifier marked GPL-3.0. That diff is offered under GPL-3.0. It is used only to measure gas.

### zk-kit lean incremental Merkle tree

- Source: the npm package `@zk-kit/lean-imt.sol` 2.0.0, from [privacy-scaling-explorations/zk-kit.solidity](https://github.com/privacy-scaling-explorations/zk-kit.solidity). Its integrity hash equals the one in Privacy Pools' `yarn.lock` (checked by [`contracts/reproduce.sh`](contracts/reproduce.sh)).
- Licence: **MIT**, as its `package.json` and `LICENSE` say. The notice is reproduced below.
- Here: `KeccakLeanIMT.sol`, a copy of `InternalLeanIMT.sol` with the node hash changed from Poseidon to Keccak-256 and the library renamed. It is added by [`1-keccak-tree-and-commitments.patch`](contracts/privacypools/patches/1-keccak-tree-and-commitments.patch), changed by [`2-leanpcs-check.patch`](contracts/privacypools/patches/2-leanpcs-check.patch), included in [`full-port.patch`](contracts/privacypools/patches/full-port.patch), and compared with the original in the two `reference-lean-imt-step-*-vs-zk-kit-2.0.0.patch` files.

```
MIT License

Copyright (c) 2024 Ethereum Foundation

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### EIP texts

- Source: [ethereum/EIPs](https://github.com/ethereum/EIPs/tree/43e55e93efa6f3be2a1bc7a95f35ecf3306c4391) at `43e55e93efa6f3be2a1bc7a95f35ecf3306c4391` (and `b65a019600003b4dd7e8a4b39bc7961f7edecd95` for the Amsterdam probes in [`gas/glamsterdam/`](gas/glamsterdam/README.md)).
- Licence: CC0, as every EIP states.
- Here: quotations in the READMEs, and two pieces of bytecode taken from the EIP texts in [`contracts/harness/frames.py`](contracts/harness/frames.py) (the EIP-8141 expiry verifier) and [`contracts/harness/run_railgun.py`](contracts/harness/run_railgun.py) (the EIP-8272 recent-root contract).

## Read only, or fetched at build time

| Project | Pinned version | Licence as read | How it is used |
|---|---|---|---|
| [tornadocash/tornado-core](https://github.com/tornadocash/tornado-core/tree/1ef6a263ac6a0e476d063fcb269a9df65a1bd56a) | `1ef6a263ac6a0e476d063fcb269a9df65a1bd56a` | `LICENSE` is GPL-3.0; `package.json` says ISC | Read only. [`circuits/overlay/.../tornado.rs`](circuits/overlay/crates/membership/quotient/src/pools/tornado.rs) re-implements the withdrawal statement in Rust from the circom source. |
| [Railgun-Privacy/circuits-v2](https://github.com/Railgun-Privacy/circuits-v2/tree/0aa2d13763a9fcfbb7b7ea9c02e004e71f1394bb) | `0aa2d13763a9fcfbb7b7ea9c02e004e71f1394bb` | None granted: `License.md` says "No License is provided for any party under any circumstances." | Read only. [`railgun.rs`](circuits/overlay/crates/membership/quotient/src/pools/railgun.rs) re-implements the transfer statement in Rust. |
| Privacy Pools circuits (same repository and commit as above) | `6f82c0b7ca0e8cfdbcb693cc15af35a457ab978a` | Apache-2.0 | Read only. [`privacy_pools.rs`](circuits/overlay/crates/membership/quotient/src/pools/privacy_pools.rs) re-implements the withdrawal statement in Rust. |
| [iden3/circomlib](https://github.com/iden3/circomlib/tree/v2.0.5) | `v2.0.5` | GPL-3.0 (`package.json`) | Read only, for the templates the circuits use. |
| [Robert-MacWha/skew-mmr](https://github.com/Robert-MacWha/skew-mmr/tree/828dacc363dd1d9126c7b0f0c70217fc7ecaff9a) | `828dacc363dd1d9126c7b0f0c70217fc7ecaff9a` | No licence file; its Solidity files say `SPDX-License-Identifier: MIT` | Fetched at build time: a Cargo dependency added by `leanpcs.patch`, and imported by `leanpcs-setup/pool`. No file of it is in this repository. |
| `circomlibjs` (npm) | 0.1.7 | GPL-3.0 (`package.json` of the installed package) | Installed at build time by `contracts/reproduce.sh` to generate RAILGUN's Poseidon library bytecode and to read Poseidon constants. [`contracts/harness/poseidon.py`](contracts/harness/poseidon.py) implements the Poseidon permutation and reads the constants from the installed package at run time. Nothing of the package is stored here. |
| OpenZeppelin Contracts and Contracts Upgradeable (npm), `poseidon-solidity` (npm) | 4.9.6 and 4.9.6 (RAILGUN); 5.1.0, 5.0.2 and 0.0.5 (Privacy Pools) | MIT (`package.json` of each installed package) | Installed at build time by `contracts/reproduce.sh`. |
| leanVM (`riscv-exploration` at `06e5c9cd`), leanerVM | as named in [`zero-knowledge/README.md`](zero-knowledge/README.md) | MIT or Apache-2.0, as leanPCS's `AGENTS.md` states | Read only, for the hiding commitment's design. |
| Foundry | 1.10.1 and 1.3.1-nightly | | Tools; not redistributed. |

Mainnet transaction data in [`mainnet/raw/`](mainnet/raw) was read from public Ethereum RPC endpoints.
