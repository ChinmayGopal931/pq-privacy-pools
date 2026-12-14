# RAILGUN contract diffs

These files are unified diffs against [Railgun-Privacy/contract](https://github.com/Railgun-Privacy/contract/tree/36bcf5ed7cf94bfafb6e1a303e1832c769c16780) at commit `36bcf5ed7cf94bfafb6e1a303e1832c769c16780`. They apply at the root of that repository, in the order of their numbers. [The contracts README](../../README.md) explains each step.

**The context lines and the removed lines in these diffs are RAILGUN's code.** RAILGUN grants no licence for it: its `package.json` says `UNLICENSED`, the Solidity files these diffs touch say `SPDX-License-Identifier: UNLICENSED`, and the repository has no licence file. Those fragments are shown only so that the changes can be reviewed. They are not covered by this repository's licence, and nothing here grants any right to them.

The changes themselves are this repository's work and are offered under its licence, MIT or Apache-2.0 at your option, to the extent that they are not RAILGUN's code. An added line that keeps most of a RAILGUN line is still partly RAILGUN's.

| File | What it changes |
|---|---|
| [`1-keccak-tree-and-commitments.patch`](1-keccak-tree-and-commitments.patch) | Keccak-256 in place of Poseidon for the tree and the note commitment |
| [`2-leanpcs-check.patch`](2-leanpcs-check.patch) | The Groth16 check replaced by a call to a leanPCS verifier |
| [`4-ml-kem-note-delivery.patch`](4-ml-kem-note-delivery.patch) | ML-KEM-768 ciphertexts in the note data |
| [`5-recent-roots-and-keyed-nonces.patch`](5-recent-roots-and-keyed-nonces.patch) | Roots published to the EIP-8272 contract; the contract no longer stores nullifiers or a root history |
| [`full-port.patch`](full-port.patch) | Steps 1 to 5 together |
| [`measure-groth16-removed.patch`](measure-groth16-removed.patch) | Measurement only: the original with the Groth16 check removed |
