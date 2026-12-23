# Pool statements on leanPCS's second route: a leanVM proof verified by recursion

[`../circuits/`](../circuits/README.md) rebuilt three privacy protocols' proofs on leanPCS's dedicated circuit and found that three deployed shapes do not fit it: the circuit holds 36 Keccak-f permutations in its largest table, and a Privacy Pools withdrawal at depths 32 and 32 needs 71. The leanPCS repository has a second route, "leanVM proofs on the EVM, by recursion". This folder asks whether that route can prove the statements that do not fit, and what it costs.

It can. The Privacy Pools withdrawal at depths 32 and 32, the RAILGUN transfer with two inputs and two outputs, and the RAILGUN transfer with one input and two outputs were each written as a leanVM program, proven by both of the route's provers, verified in Rust, and accepted by the route's verifier contract in leanPCS's modified EVM. The contract reads 577 bytes and executes for 27,021 gas, for all three. The price is in the prover: the second proof needed about 10.4 GiB of memory for every statement, and on the 16 GB laptop used here every such run swapped, so no proving time for it below is a fair measure of speed.

## What was shown and what was not

Shown, by running code on synthetic inputs:

- The route is not tied to signature aggregation. Four programs other than leanPCS's own went through it here: the three pool statements and a hash chain. leanVM's Keccak VM runs programs written in its language, and leanPCS's provers and contract generator take a program's execution trace and build everything else from it, within the limits listed under [stage 2](#stage-2-how-another-statement-enters-the-route).
- Each of the three statements, as a leanVM program, runs on exactly the witnesses that the dedicated circuit of `../circuits` accepts: 158 test cases, on which the program, the dedicated circuit and an independent reference agree, among them wrong Merkle paths, wrong nullifiers, wrong amounts and changed public signals.
- For each statement at its deployed depth: the first proof was made and verified in Rust; the second proof's circuit, which is the first proof's verifier, was filled with that proof and checked position by position; the second proof was made and verified in Rust; the contract accepted the real calldata with a frame declaring the seven claims, and refused every one of 1,152 flipped calldata bits, a missing claim and seven changed claims.
- leanPCS's own end-to-end test of this route, on its own proof of 128 signatures, reproduces its documented calldata, gas and proof fingerprints on this machine.

Not shown:

- **Nothing here is zero knowledge, secure or post-quantum because it ran.** Neither route's proofs are zero knowledge today. This route has no zero-knowledge design at all: its documents say the second proof needs none because the first has none. In the RAILGUN program the witness holds the spending key.
- **No proving time for the second proof is usable.** Every run that made it swapped out between 3.8 and 6.0 GB of memory. The times show that the proofs complete and verify.
- **leanPCS's timed pipeline was not reproduced.** Its `pipeline` test, the source of the "2.3 s and 15.6 GB" figure, was not run: it needs more memory than this machine could give. Its lighter end-to-end test was run instead.
- **The contract does not check the proof data.** As in `../circuits`, the opening proofs (1.9 MB here) are verified in Rust only. In the leanPCS draft the protocol checks them once for a whole block.
- **No pool contract was built**, and nothing here was audited: not the programs, not the generators, not the tests.
- **leanPCS's security analysis is not known to cover these shapes.** Its machine-checked bounds are stated at its 128-signature shape, and its documents call the soundness at other shapes "modelled only".

## Terms

- **leanVM, Keccak VM.** leanVM is a small virtual machine built to be proven. Its memory is write-once and holds elements of a binary field of 192 bits. The Keccak VM is leanVM at commit `9d50c92a3`, whose six instructions are `XOR`, `MUL`, `SET`, `DEREF`, `JUMP` and `SHA3`; one `SHA3` instruction is one Keccak-f permutation. This is the leanVM commit leanPCS builds on. leanVM itself has since moved on.
- **Program.** A source file in leanVM's language, which leanVM compiles to bytecode. Here: [`src/leanvm/programs/`](src/leanvm/programs).
- **Advice.** Values the prover hands the program while it runs (the private inputs, and helpers such as bits and inverses). The machine does not constrain them. The program must.
- **Trace.** The record of one run of a program: every instruction executed and the final memory. leanPCS's provers start from it.
- **First proof.** A proof that the trace is a valid run of the program on the public input (leanPCS calls it π1). Its size grows with the run. It is never sent on chain.
- **Second proof.** A proof that the first proof's verifier accepts (π2). Its circuit is that verifier, compiled; it has 2^24 positions for every statement here. The contract checks this proof. This step is the recursion.
- **Shape.** The sizes the first proof's verifier is built for: the logarithm of the memory size, of the bytecode size, and of each of the six instruction tables' row counts. The contract is generated for one program and one shape.
- **Claim, proof data.** Each proof reduces to claims of the form "this committed table, read as a polynomial, takes this value at this point": three for the first proof and four for the second. The opening proofs that show the claims hold are the proof data. The contract checks that the transaction declares the seven claims. It does not read the proof data.
- **Swap-out, clean run.** A run is clean when the system's swap-out counter did not move while it ran. Medians are taken over clean runs only.

## Results

### The statements as programs

| Statement | Permutations of the statement | Permutations added | Instructions run | Memory cells used | Dedicated circuit: rows |
|---|---:|---:|---:|---:|---:|
| Privacy Pools withdrawal, depths 32 and 32 | 71 | 0 | 6,400 | 7,324 | 8,152,857 (2^23 table, outside the prototype's parameters) |
| RAILGUN transfer, 2 inputs x 2 outputs, depth 16 | 44 | 21 | 4,601 | 5,442 | 5,019,556 (2^23 table, outside the prototype's parameters) |
| RAILGUN transfer, 1 input x 2 outputs, depth 16 | 25 | 40 | 3,008 | 3,833 | 2,851,447 (2^22 table) |

The first proof's verifier refuses a hash table of fewer than 65 rows, so the two RAILGUN programs end with permutations of a constant that nothing reads (see [How another statement enters](#stage-2-how-another-statement-enters-the-route)).

### The whole route on this laptop

One run a row. Every run swapped out, so these times are "completed and verified, timing not usable".

| Statement | Fixture | Swap-out | First proof and its openings | Second proof | Its four openings | Sum | Peak memory footprint | Peak resident memory | Log |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Privacy Pools withdrawal, 32 and 32 | 1 | 5,538 MB | 0.167 s | 7.33 s | 11.59 s | 19.09 s | 10.39 GiB | 3.91 GiB | [`privacy-pools-32-32.fixture1.full.first-run.txt`](logs/privacy-pools-32-32.fixture1.full.first-run.txt) |
| Privacy Pools withdrawal, 32 and 32 | 2 | 4,960 MB | 0.200 s | 7.98 s | 9.54 s | 17.71 s | 10.39 GiB | 4.20 GiB | [`privacy-pools-32-32.fixture2.full.txt`](logs/privacy-pools-32-32.fixture2.full.txt) |
| RAILGUN transfer, 2 x 2, depth 16 | 1 | 3,756 MB | 0.174 s | 7.66 s | 8.15 s | 15.98 s | 10.39 GiB | 4.37 GiB | [`railgun-2x2-16.fixture1.full.txt`](logs/railgun-2x2-16.fixture1.full.txt) |
| RAILGUN transfer, 1 x 2, depth 16 | 1 | 5,985 MB | 0.181 s | 8.93 s | 11.82 s | 20.92 s | 10.39 GiB | 2.92 GiB | [`railgun-1x2-16.fixture1.full.txt`](logs/railgun-1x2-16.fixture1.full.txt) |

The sum leaves out what is done once per program and not per proof: compiling the second proof's circuit (0.8 s) and committing its setup tables (1.5 to 1.9 s). It also leaves out making the trace (0.03 s) and verification.

The first proof alone is small, and the light runs, which stop before the second proof, were clean. One run each:

| Statement | First proof, to its transcript | With its three openings | Rust verification | Transcript | Its opening proofs | Peak resident memory |
|---|---:|---:|---:|---:|---:|---:|
| Privacy Pools withdrawal, 32 and 32 | 0.115 s | 0.173 s | 7.1 ms | 8,464 B | 670,120 B | 0.15 GB |
| RAILGUN transfer, 2 x 2, depth 16 | 0.106 s | 0.162 s | 7.1 ms | 8,464 B | 672,296 B | 0.15 GB |
| RAILGUN transfer, 1 x 2, depth 16 | 0.117 s | 0.177 s | 6.8 ms | 8,464 B | 675,688 B | 0.15 GB |

The logs: [`privacy-pools-32-32.fixture1.circuit.txt`](logs/privacy-pools-32-32.fixture1.circuit.txt), [`railgun-2x2-16.fixture1.circuit.txt`](logs/railgun-2x2-16.fixture1.circuit.txt) and [`railgun-1x2-16.fixture1.circuit.txt`](logs/railgun-1x2-16.fixture1.circuit.txt).

### The contract check, and the two routes side by side

| Statement | Route | Calldata | Claims | Frame of claims | Execution gas | Proof data, Rust only | Proving, this laptop | Peak memory footprint |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Privacy Pools withdrawal, 32 and 32 | dedicated circuit, 2^23 rows, outside the prototype's parameters | 273 B | 3 | 97 B | 16,013 | 947,160 B | 22.7 s, all 3 runs swapped | 11.63 GiB |
| | recursion | 577 B | 7 | 225 B | 27,021 | 1,935,800 B | 19.1 s and 17.7 s, 2 runs, both swapped | 10.39 GiB |
| RAILGUN transfer, 2 x 2, depth 16 | dedicated circuit, 2^23 rows, outside the prototype's parameters | 273 B | 3 | 97 B | 16,013 | 949,144 B | 25.2 s, all 3 runs swapped | 11.63 GiB |
| | recursion | 577 B | 7 | 225 B | 27,021 | 1,940,600 B | 16.0 s, 1 run, swapped | 10.39 GiB |
| RAILGUN transfer, 1 x 2, depth 16 | dedicated circuit, 2^22 rows | 273 B | 3 | 97 B | 15,753 | 912,648 B | **5.48 s**, median of 4 clean runs | 5.86 GiB |
| | recursion | 577 B | 7 | 225 B | 27,021 | 1,940,664 B | 20.9 s, 1 run, swapped | 10.39 GiB |

The dedicated circuit's rows are from [`../circuits/results.json`](../circuits/results.json). The last statement is the only one that fits the dedicated circuit's 2^22 rows, so the only one where its figures are inside the prototype's parameters and come from clean runs. There the dedicated circuit is the cheaper one on every count: half the calldata, fewer than half the claims, 58% of the gas, half the proof data, and a prover that fits a 16 GB machine without swapping. The recursion's one advantage is that it has no size limit near these statements.

The 577 bytes are the route's own format: 32 bytes of public input, two commitments of 56 bytes, 18 field elements of 24 bytes and one byte that names the frame of claims. They do not depend on the statement. A pool would add its public signals in calldata, as on the dedicated route (257 bytes for Privacy Pools, 193 and 161 for the two RAILGUN shapes), and one `keccak256` over them.

leanPCS's draft pricing formula gives 63,328 gas for this call with its frame, against 31,680 for the dedicated circuit's. That is a formula applied to the measured sizes, not a measurement (`draft_model_gas` in the logs).

### Does the cost depend on the size of the statement?

The second proof does not, to first order: its circuit is the first proof's verifier, which has 2^24 positions at every size tried, so its tables, its memory, its calldata and its number of claims are fixed. The first proof does. The gas moves a little, with how the verifier's circuit is laid out.

Hash chains of several lengths, which are not pool statements, and leanPCS's own two shapes:

| Run | Hash instructions | First proof with openings | Its peak resident memory | Second proof's circuit: positions used of 2^24 | Contract code | Execution gas |
|---|---:|---:|---:|---:|---:|---:|
| Hash chain | 65 | 0.153 s | 0.12 GB | 14,161,952 (84.4%) | 12,335 B | 26,946 |
| Hash chain | 71 | 0.140 s | 0.12 GB | 14,161,952 (84.4%) | 12,335 B | 26,946 |
| Privacy Pools withdrawal, 32 and 32 | 71 | 0.173 s | 0.15 GB | 14,300,832 (85.2%) | 12,370 B | 27,021 |
| Hash chain | 512 | 0.212 s | 0.18 GB | 14,560,640 (86.8%) | 12,754 B | 27,840 |
| Hash chain | 4,096 | 0.858 s | 0.90 GB | 15,225,232 (90.7%) | 12,720 B | 27,766 |
| leanPCS, 128 signatures | 17,712 | not run here | not run here | 16,413,312 (97.8%), read | 14,328 B | 31,212 |
| leanPCS, 400 signatures | 55,316 | not run here | not run here | 16,684,592 (99.4%), read | 16,287 B | 35,452 |

The gas for the chains and the pool statements is the contract's execution on sample calldata, measured as leanPCS's own `real_gas` test measures it; for the three pool statements the real calldata gave the same 27,021. The two leanPCS rows are that test itself, run here ([`leanpcs-real_gas.txt`](logs/leanpcs-real_gas.txt)); their positions are read from leanPCS's `SPEC-REC.md`.

What this shows: from 65 to 55,316 permutations the contract's gas goes from 26,946 to 35,452 and the calldata stays 577 bytes. What it does not show: the chain is leanVM's own test loop, with a different mix of instructions from a pool statement, so its first-proof times are not a pool's.

The route's own ceiling is far above a pool statement. leanPCS documents a capacity of about 2^16 permutations for the first proof. How much of that a signature check takes depends on the scheme. leanPCS's reference workload is XMSS signatures, the scheme meant for validators, at about 138 permutations each. A wallet would use leanSPHINCS, which takes about 920: leanVM's benchmark of 500 leanSPHINCS signatures runs 2^18.818 permutations. So a leanSPHINCS check inside a RAILGUN transfer, which `../circuits` had to replace by knowledge of a key, would fit here. (Inferred from those figures. Not built.)

## Stage by stage

### Stage 1: leanPCS's own pipeline on this machine

What ran:

- **The trace of leanPCS's benchmark.** leanVM at `9d50c92a3`, patched by leanPCS's own `dump_keccak/apply.sh`, wrote the trace of its aggregate of 128 signatures. Its row counts are the ones leanPCS records as its reference: 24,260, 36,229, 24,626, 35,812, 15,509 and 17,712 ([`logs/trace-xmss128.log`](logs/trace-xmss128.log)).
- **leanPCS's `real_end_to_end` test.** It makes the second proof on leanPCS's committed first proof of 128 signatures, verifies its four openings and runs the contract.
  - With leanPCS's allocator setting, which never returns freed memory to the system, the run was stopped after 41 s by this folder's disk guard: the process had reached 9.2 GiB, the system had swapped out 7.3 GB, and the swap files had taken the free disk space from 6.6 GiB to under 2.5 GiB, on its way to 1.5 GiB ([`leanpcs-real_end_to_end-128.default-allocator.txt`](logs/leanpcs-real_end_to_end-128.default-allocator.txt)).
  - With the allocator told to return freed memory (one environment variable, no code change), the test passed: second proof 6.6 s, its openings 8.5 s, 577 bytes of calldata, 31,212 gas of execution, 7 claims, every one of 576 calldata bytes flipped and rejected. Peak footprint 10.65 GiB, swap-out 4,509 MB, so the times are not usable ([`leanpcs-real_end_to_end-128.txt`](logs/leanpcs-real_end_to_end-128.txt)). The first bytes of the hashes of the second proof and of its openings, `25661e9e` and `34d03681`, are the ones leanPCS pins in its `pipeline` test: by leanPCS's own check, this machine made the same proof.
- **leanPCS's `real_gas` test**: 31,212 gas at 128 signatures and 35,452 at 400, as documented ([`leanpcs-real_gas.txt`](logs/leanpcs-real_gas.txt)).

What did not run:

- **leanPCS's `pipeline` test**, which times both provers from the trace over warm passes. Its two provers overlap, and leanPCS reports a peak of 15.6 GB for it. The lighter test above already swapped out 4.5 GB and left 2.5 GiB of disk free at its worst moment, so this one was not attempted. leanPCS's prover figures (2.29 s, of which 0.74 s the second proof and 0.51 s its openings, on 8 cores of a server) are therefore read, not reproduced.
- The first proof at 128 signatures was not made here either.

Every later stage uses the same allocator setting. It changes no proof. It does change timing: the provers pay for fresh pages that leanPCS's setting would have kept.

### Stage 2: how another statement enters the route

What I read in the two repositories, and then exercised in stages 3 and 4:

1. **The statement is a leanVM program.** leanVM at `9d50c92a3` has a compiler for a Python-shaped language (`crates/lean_compiler/zkDSL.md` in its tree) and an interpreter. Nothing ties it to signatures.
2. **The program's run becomes a trace.** leanPCS's patch makes leanVM write the trace of any program it is asked to prove.
3. **leanPCS's provers and contract generator take the trace's shape and bytecode as inputs.** Its test code computes the program's setup commitment from the bytecode, records the first proof's verifier for the shape, compiles the second proof's circuit from that record, and generates the contract from the circuit. [`src/leanpcs/pool_recursion.rs`](src/leanpcs/pool_recursion.rs) calls the same functions in the same order as leanPCS's `pipeline.rs`, `pi2_real.rs` and `prove_real.rs`, on a trace of another program. It changes no leanPCS file.

What has to be written for a new statement is therefore one program, and the code that turns a witness into the program's advice. What has to be accepted is a list of limits, each of which I ran into:

- **Two public cells of 16 bytes.** The public input is 32 bytes. The programs publish `y` alone. The dedicated circuit's second public value, the root, is not lost: it is inside `y`'s preimage in all three statements. The contract receives `y` with each group of eight bytes reversed.
- **At least 65 hash instructions.** leanPCS's verifier for the first proof refuses a hash table of height below 7 (`Shape::validate`; read, then met in the RAILGUN programs, which are padded to 65).
- **The contract is for one program and one shape.** The shape's heights enter the contract's constants; the exact row counts are part of each proof. A program whose instruction count depends on the witness could cross a power of two and no longer match its contract. The three programs here do the same work for every witness, which the test cases confirm (every accepted case of a program has the same row counts).
- **The hash instruction is not Keccak-256 by itself.** It is one Keccak-f permutation after XORing Keccak's final padding bit into the state, and the language's own padding byte is SHA3's. The programs place Keccak-256's padding themselves, and cancel the instruction's bit in the first block of the one two-block hash. The generators' headers explain it.
- **No integers.** The machine's addition is XOR. The value checks (a sum of two 128-bit values, a 120-bit range, a comparison with 32) are written on bits, with a ripple-carry adder.
- **Advice is unconstrained.** Every bit, inverse and split of a cell that the program takes from the prover has to be pinned by the program. See [the tests](#tests-that-bad-inputs-are-rejected).
- **A program IV I did not choose.** leanPCS's test code passes a 32-byte constant, its reference program's, into the first proof's transcript. I used it unchanged. The program itself is bound by its setup commitment, which is computed from its bytecode.

### Stage 3: the Privacy Pools withdrawal

[`src/leanvm/programs/privacy_pools_32_32.py`](src/leanvm/programs/privacy_pools_32_32.py), written by [`src/leanvm/gen_privacy_pools.py`](src/leanvm/gen_privacy_pools.py), is the statement of [`../circuits/README.md`](../circuits/README.md#privacy-pools-withdrawal) with the same hashes over the same bytes: 70 Keccak-256 calls, 71 permutations. It keeps the run-time depth of the original: each of the 32 levels of each tree computes its hash and keeps the node where the sibling is zero.

What ran, in order, each step checked before the next:

1. The program against 76 test cases whose verdicts come from the dedicated circuit ([`logs/check-privacy-pools-small.txt`](logs/check-privacy-pools-small.txt), [`logs/check-privacy-pools-full.txt`](logs/check-privacy-pools-full.txt)).
2. The trace of fixture 1 at depths 32 and 32, the fixture `pool_proofs privacy-pools 32 32 1` proves on the dedicated route. Its public input is that run's `y`.
3. The first proof and its three openings; leanPCS's Rust verifier; five flipped proof bytes and three flipped public-input bytes refused.
4. The second proof's circuit, compiled from the first proof's verifier and filled with the first proof: 14,300,832 of 2^24 positions, every position's constraint checked.
5. The second proof and its four openings; the Rust verifier with every identity enforced; the openings verified.
6. The contract on the real calldata, with a frame declaring the seven claims: accepted at 27,021 gas. Refused: each of 576 calldata bytes flipped at two bits, a frame with one claim missing, and each of the seven claims changed.

Two fixtures ran the whole way, fixture 1 and fixture 2 of `pool_proofs`, with the same sizes and the same gas. Both runs swapped out.

leanVM's own prover, which is another proof system that no contract here verifies, proves the same program in 0.03 s ([`logs/leanvm-native.txt`](logs/leanvm-native.txt)). It is listed only to show that the program is an ordinary leanVM program.

### Stage 4: the RAILGUN transfers

[`src/leanvm/programs/railgun_2_2_16.py`](src/leanvm/programs/railgun_2_2_16.py) and [`railgun_1_2_16.py`](src/leanvm/programs/railgun_1_2_16.py), written by [`src/leanvm/gen_railgun.py`](src/leanvm/gen_railgun.py), are the statement of [`../circuits/README.md`](../circuits/README.md#railgun-transfer): 43 and 24 Keccak-256 calls, 44 and 25 permutations, the signature check replaced by knowledge of the spending key as there. The same six steps ran for each, on fixture 1 of `pool_proofs railgun 2 2 16` and `pool_proofs railgun 1 2 16`, after 82 test cases ([`logs/check-railgun-small.txt`](logs/check-railgun-small.txt), [`logs/check-railgun-full.txt`](logs/check-railgun-full.txt)). Each ran the whole way once.

## How the statements were written for the VM

The rules of `../circuits` hold: every field element of an original is a 32-byte word, every hash of the original is one Keccak-256 call over the same words in the same order, and `y` is the Keccak-256 of the original's public signals followed by one flag byte. A word is two memory cells of 16 bytes.

Differences from the dedicated circuits, none of which changes which witnesses are accepted (the test cases compare exactly that):

1. **A failed check stops the run.** The dedicated circuit cannot fail, so a failed check sets a flag byte in `y`'s preimage. A leanVM program can assert. Here the flag byte is the constant zero and a failed check leaves the program without a valid run, so there is no trace to prove. `y` is the same value.
2. **One public value.** `y` alone, as explained above.
3. **RAILGUN's input values.** The circuit takes a full word and lets the balance force it below 2^128. The program asserts that the high half of the word is zero and adds the low halves. An input value of 2^128 or more is refused on both routes, by different checks.
4. **RAILGUN's added permutations**, to reach 65 hash rows.
5. **The existing value in Privacy Pools** is the sum of the remaining and the withdrawn value, as in the circuit.

No domain separation was added, as in `../circuits`.

## Tests that bad inputs are rejected

**The program against the dedicated circuit.** [`src/fixtures/pool_fixtures.rs`](src/fixtures/pool_fixtures.rs) is an example for the patched leanPCS checkout of `../circuits`. For each test case it writes the witness, the public signals a prover claims, the statement `(y, root)` the contract would compute from those signals, and the dedicated circuit's own verdict: whether `build(&witness).evaluate()` equals that statement. The cases are the honest and the bad cases of the circuits' unit tests and of `pool_proofs reject`, on real trees of depth 4 and 5 and at depth 2, and the measured fixtures at full depth with bad cases added.

[`src/leanvm/pool-trace`](src/leanvm/pool-trace/src/main.rs) then decides each case twice more: with a reference of the statement written with the `sha3` crate's Keccak-256, outside any prover, and by asking leanVM's interpreter whether the program has a run for the public input `y`. All three must agree.

| Cases file | Cases | Accepted | Rejected | Disagreements | Log |
|---|---:|---:|---:|---:|---|
| Privacy Pools, depths 5 and 2 | 67 | 13 | 54 | 0 | [`check-privacy-pools-small.txt`](logs/check-privacy-pools-small.txt) |
| Privacy Pools, depths 32 and 32 | 9 | 3 | 6 | 0 | [`check-privacy-pools-full.txt`](logs/check-privacy-pools-full.txt) |
| RAILGUN 1 x 2 and 2 x 2, depths 4 and 2 | 66 | 6 | 60 | 0 | [`check-railgun-small.txt`](logs/check-railgun-small.txt) |
| RAILGUN 2 x 2 and 1 x 2, depth 16 | 16 | 6 | 10 | 0 | [`check-railgun-full.txt`](logs/check-railgun-full.txt) |

Rejected, among others, with the line of the program that refuses printed in the log:

- Privacy Pools: a wrong state sibling, a wrong side, a sibling zeroed out, a commitment that is not in the tree, a wrong association-set sibling or side, another label; a claimed nullifier hash that is not the note's, another nullifier in the witness, a new nullifier equal to the existing one; withdrawing more than the note holds, a claimed value above 128 bits or other than the one subtracted, a new commitment that keeps too much; a declared depth above the maximum; each of the eight public signals changed.
- RAILGUN: a wrong sibling, a note that is not in the tree, a wrong position, for the first input and for the second; a claimed nullifier of another position, another nullifying key; an output one more, one less, or 2^100 more than the inputs allow; an output above 120 bits, an input of 2^128 or more; another spending key, another token; another bound-parameters hash, another output commitment, the outputs swapped, another root.

As on the dedicated route, one case is accepted by design: a note that is not in the tree, with the signals that witness itself reaches, gives a valid run for a root that is not the tree's. The contract's list of known roots is what refuses it. The cases named `own-signals` record this for both routes.

**Bad advice.** `pool-trace hints` takes an accepted case and changes one value of the advice at a time: an index bit or a depth bit that is neither 0 nor 1, a zero or a wrong inverse for a nonzero sibling cell, a cell outside its 128 bits, a lane outside its 64 bits (which would otherwise let the prover change the lane packed beside it), an input value's high half, an output's bit 120. All 38 are refused ([`logs/check-bad-advice.txt`](logs/check-bad-advice.txt)). This is a test of the checks I thought of, not a proof that no advice is left free. An inverse given for a sibling cell that is zero is free by design: it is multiplied by zero.

**Removing a check.** A test that passes says little unless it would fail without the check. [`mutation_check.py`](mutation_check.py) removes one check at a time from the programs and reruns the two tests above ([`logs/mutation.txt`](logs/mutation.txt)). Of 13 removals, 9 are noticed: both depth bounds, the nullifier inequality, the zero-sibling rule, the nonzero flag of a sibling cell and the index bit in Privacy Pools; the balance, the shared root and the high half of an input value in RAILGUN. Four are not, for different reasons:

- **The check that a value is the integer its 128 bits spell** (Privacy Pools' withdrawn and remaining values). leanVM's interpreter computes those bits from the value itself, so these tests cannot give the program bits that disagree with the value. This is the check that ties the amounts the program adds to the amounts it hashes, and nothing here exercises it.
- **RAILGUN's bound of an output to 120 bits.** The bad advice with bit 120 set is refused at this check: the log names its line. With the check removed, the balance refuses the same advice, so the removal goes unnoticed. No test case has outputs that balance with one of them above 120 bits.
- **The check that the context's lanes are 64 bits.** With it removed the bad advice still reaches another `y`. A test would need the `y` of the value that the bad lane puts in its place.
- **The check that a sibling cell's nonzero flag is 0 or 1** is redundant: the check beside it already forces that.

The index bit is noticed for a harmless reason: at a level whose sibling is zero the bit changes nothing, so without the check a bit that is neither 0 nor 1 is accepted there. Where every level hashes, the same bad bit is still refused, because it reaches another `y`.

**The proofs.** On each of the measured runs, leanPCS's Rust verifier refused five flipped bytes of the first proof and three flipped bytes of the public input, and the contract refused 1,152 flipped calldata bits, a missing claim and seven changed claims.

What these tests do not cover: a prover who writes a trace by hand, without the interpreter. Refusing that is the job of the first proof's soundness, which this folder does not test beyond the flipped bytes.

## What a pool would have to accept to use this route

- **A prover of about 10.4 GiB**, whatever the statement, against 5.9 GiB for a dedicated circuit that fits 2^22 rows. leanPCS reports 15.6 GB for its own pipeline. On this 16 GB laptop it never ran without swapping, and a phone or a browser tab has less.
- **Twice the on-chain footprint**: 577 bytes against 273, seven claims against three, 27,021 gas against 15,753, and 1.9 MB of proof data for the block to aggregate against 0.9 MB.
- **No zero knowledge, and no design for it.** The dedicated route's protocol is designed to be zero knowledge over a zero-knowledge commitment scheme, which the repository does not have: its openings are not hiding. This route has neither: the first proof's transcript and openings are functions of the VM's memory, which holds the witness.
- **A longer list of trusted or unproven pieces**: leanVM at a commit it has since left, its compiler, and a program whose advice must be pinned by hand; a first proof whose Fiat-Shamir shape leanPCS describes as its own and not leanVM's; machine-checked bounds stated at one shape, the 128-signature one; and a contract generated per program and shape, whose constants (two setup commitments, a circuit digest) a deployer must recompute. (Read in leanPCS's `AGENTS.md`, `SPEC-REC.md` and `KECCAK.md`.)
- **Its limits on the statement**: 32 bytes of public input, at least 65 hash instructions, a fixed shape.

What it would get: no ceiling near these statements. The route that cannot hold 37 permutations is replaced by one that documents about 65,000.

## How to reproduce

You need a recent Rust toolchain with edition 2024 support, Git, a POSIX shell and Python 3, and network access to GitHub and crates.io.

```sh
sh reproduce.sh "$(mktemp -d)"                 # light: about 5 minutes, under 1 GB of memory
HEAVY=1 sh reproduce.sh "$(mktemp -d)"         # also the runs that make the second proof: about 11 GB each
python3 -B summarize.py | diff -u results.json -
```

[`reproduce.sh`](reproduce.sh) clones leanPCS at `0539959` and fetches leanVM at `9d50c92a3`, adds this folder's sources to them, builds, regenerates the programs and compares them with the ones kept here, runs every test, writes the traces and runs the light measurements. `FIXTURES=1` also rebuilds the test cases from the circuits of `../circuits` and compares them with the ones kept here. Its header lists the other switches. The light logs kept here were written by this script, run from empty directories on this machine. The heavy logs were written by its heavy step, one case at a time, except the first Privacy Pools log and leanPCS's two test logs, which were written by the same commands run by hand before the script had that step. The last command checks [`results.json`](results.json) against the logs.

The sources:

| File | What it holds |
|---|---|
| [`src/leanvm/gen_privacy_pools.py`](src/leanvm/gen_privacy_pools.py), [`gen_railgun.py`](src/leanvm/gen_railgun.py) | The generators of the programs, with the explanation of how the VM's hash instruction is made to compute Keccak-256. |
| [`src/leanvm/programs/`](src/leanvm/programs) | The generated programs, at the measured depths and at the tests' depths. |
| [`src/leanvm/pool-trace/`](src/leanvm/pool-trace/src/main.rs) | A program for the leanVM tree: the reference of both statements, the advice, the test of every case, the bad advice, the trace of a case. |
| [`src/leanpcs/pool_recursion.rs`](src/leanpcs/pool_recursion.rs) | A test for leanPCS: the route on one trace, step by step. |
| [`src/fixtures/`](src/fixtures) | The example that writes the test cases from the dedicated circuits, and the cases. |
| [`mutation_check.py`](mutation_check.py) | One check removed from the programs at a time, and whether the tests notice. |
| [`measure.sh`](measure.sh), [`summarize.py`](summarize.py) | One measured run with its swap counters; the logs turned into `results.json`. |

## Measurements

Host: an Apple M1 Pro with 10 cores (8 performance cores) and 16 GB, Rust 1.99.1, release mode, `RUSTFLAGS="-C target-cpu=native"`, `LEANVM_NUM_THREADS=4` as in `../circuits`, on December 14, 2026. [`measure.sh`](measure.sh) runs one command in one process and records, as `../circuits/measure.sh` does, the system's swap counters, free and inactive pages, swap in use and load average before and after, and the process's peak resident set and peak memory footprint from `/usr/bin/time -l`. One heavy job ran at a time. Other work was running on the machine: the one-minute load average at the start of the heavy runs was between 10 and 25.

**Memory.** The peak memory footprint also counts the process's pages that the system compressed or swapped out, so it is the measure of what the prover needs. It was 10.39 GiB in every run that made the second proof, for all three statements, and 10.65 GiB in leanPCS's own test. The resident peak was between 2.9 and 4.4 GiB for the pool statements and 6.3 GiB in leanPCS's test: much of the prover's memory was in swap while it ran.

**Swap and disk.** Between 12 and 17 GB of swap was in use throughout. macOS grows its swap files into free disk space, and this machine had under 7 GiB free. Each heavy run pushed the free space down to between 1.3 and 2.6 GiB for some minutes, at its end or just after. `measure.sh` therefore watches the free space once a second and stops a run that takes it below a threshold, and `reproduce.sh` waits for the space to come back before the next run. One run was stopped this way (stage 1). On a machine with 16 GB this is the practical limit of the route, more than time is.

**The allocator.** leanPCS's test programs use an allocator set never to return freed memory, which suits a server with memory to spare. The one run made here with that setting was stopped by the disk guard before the second proof was finished: 7.3 GB swapped out in 41 s. All later runs set `_RJEM_MALLOC_CONF=dirty_decay_ms:0,muzzy_decay_ms:0`, which returns freed memory at once, and the same test then finished in 20 s under a stricter guard. That is one run each way. The likely reason is that pages the allocator keeps look like data to the system, which swaps them out. (Inferred. Not measured.) No proof changes with the setting: the hashes of leanPCS's own proof are the pinned ones.

**What the times cover.** "First proof" runs from the placed trace to the proof's transcript, and "with its openings" adds its three opening proofs: these are leanPCS's own phases. "Second proof" and "its four openings" likewise. Left out: writing the trace (0.03 s), the work done once per program (the first proof's setup commitment and recorded verifier, the second proof's circuit, 0.8 s, and its setup commitment, 1.5 to 1.9 s), and verification. The dedicated route's "indexing", 0.2 to 0.9 s, is the counterpart of that once-per-program work.

**Proof data** is counted as leanPCS counts it: 24 bytes for each field element of a transcript, 8 for each word of an opened row, 32 for each sibling hash.

**Rust verification.** The first proof: 7 ms for the reduction and its three openings together. The second proof: between 0.05 and 0.15 ms for the reduction, and 16 to 87 ms for its four openings in these swapped runs.

Every heavy run:

| Run | Completed | Swap-out | Swap-in | Process wall time | Footprint | Resident | Lowest free disk | Log |
|---|---|---:|---:|---:|---:|---:|---:|---|
| leanPCS `real_end_to_end`, its allocator setting | stopped by the disk guard | 7,317 MB | 1,797 MB | 40.9 s | 9.17 GiB | 3.44 GiB | 1.5 GiB | [`leanpcs-real_end_to_end-128.default-allocator.txt`](logs/leanpcs-real_end_to_end-128.default-allocator.txt) |
| leanPCS `real_end_to_end` | yes | 4,509 MB | 469 MB | 20.1 s | 10.65 GiB | 6.30 GiB | 2.5 GiB | [`leanpcs-real_end_to_end-128.txt`](logs/leanpcs-real_end_to_end-128.txt) |
| Privacy Pools, fixture 1 | yes | 5,538 MB | 1,119 MB | 23.1 s | 10.39 GiB | 3.91 GiB | 2.4 GiB | [`privacy-pools-32-32.fixture1.full.first-run.txt`](logs/privacy-pools-32-32.fixture1.full.first-run.txt) |
| Privacy Pools, fixture 2 | yes | 4,960 MB | 1,329 MB | 23.7 s | 10.39 GiB | 4.20 GiB | 1.6 GiB | [`privacy-pools-32-32.fixture2.full.txt`](logs/privacy-pools-32-32.fixture2.full.txt) |
| RAILGUN 1 x 2, fixture 1 | yes | 5,985 MB | 1,250 MB | 28.8 s | 10.39 GiB | 2.92 GiB | 1.3 GiB | [`railgun-1x2-16.fixture1.full.txt`](logs/railgun-1x2-16.fixture1.full.txt) |
| RAILGUN 2 x 2, fixture 1 | yes | 3,756 MB | 587 MB | 21.6 s | 10.39 GiB | 4.37 GiB | 2.6 GiB | [`railgun-2x2-16.fixture1.full.txt`](logs/railgun-2x2-16.fixture1.full.txt) |

The lowest free disk is the lower of the lowest seen during the run and the value just after it.

## What failed, was skipped, or is uncertain

Failed or not possible:

- **No clean run of the second proof**, for any statement, and I do not think one is possible on this machine while it is in use: the prover's 10.4 GiB do not fit beside the rest.
- **leanPCS's `real_end_to_end` with its own allocator setting** did not complete here. Its one run was stopped when the free disk space fell below 2.5 GiB. I did not try it again with a lower threshold.
- **leanPCS's `pipeline` test was not run.**

Skipped:

- **Repeats.** Privacy Pools ran the whole way twice, each RAILGUN shape once. More runs would have added swapped timings and more load on the disk, and no usable median.
- **The first proof at leanPCS's own sizes**, and any statement between 4,096 and 17,712 permutations.
- **The other shapes of `../circuits`** (Tornado Cash, RAILGUN with three outputs, Privacy Pools at other depths). The generators take the depths and counts as arguments.
- **A pool contract**, the opening proofs on chain, and a hash-based signature for RAILGUN.
- **leanPCS's soundness calculator** for these shapes. `params/leanvm_univariate_params.py` prints the first proof's modelled bounds for leanPCS's own workloads. I did not adapt it to the pool shapes.
- **Which table sizes leanPCS's commitment parameters cover.** A pool statement's first proof commits tables of 2^18, 2^20 and 2^22 words, against 2^23, 2^26 and 2^27 at 128 signatures. leanPCS's `AGENTS.md` speaks of certified parameters from 2^15 to 2^28 words, and its `SPEC-REC.md` (§8) of 2^24 to 2^28 only. I did not resolve which holds for the small tables.

Choices I was unsure about:

1. **The allocator setting.** The one heavy run without it was stopped, so every heavy number here was made with it. It is the one deviation from "leanPCS as it is", and it is an environment variable.
2. **Four threads**, to match `../circuits`. leanPCS's figures use eight.
3. **Constant work in Privacy Pools.** A program could skip the hash of a level whose sibling is zero, which the circuit cannot. Then the instruction counts would depend on the tree, and the shape might not be fixed. I kept the circuit's behaviour.
4. **The flag byte as a constant.** It keeps `y` equal to the dedicated route's. A design made for this route would drop the byte.
5. **The padding permutations in RAILGUN** are hashes of a constant. Anything that fills the table would do.
6. **`y` alone as the public input**, with the root inside it.
7. **leanPCS's program IV**, unchanged.

## Evidence

Each claim is marked **ran** (code was run and the log is kept), **read** (read in a source) or **inferred** (reasoned, not run). Logs are in [`logs/`](logs); [`results.json`](results.json) has every run. In the logs the absolute path of the work directory is replaced by `<work>`; nothing else in them is changed.

| Claim | Basis | Where |
|---|---|---|
| The trace of leanPCS's 128-signature benchmark has leanPCS's reference row counts | ran | `logs/trace-xmss128.log`; leanPCS `crates/leanvm/statement/src/shapes.rs` |
| leanPCS's end-to-end test passes here: 577 B, 31,212 gas, 7 claims, its pinned proof fingerprints | ran | `logs/leanpcs-real_end_to_end-128.txt`; the pinned values are `REFERENCE_PRINTS` in leanPCS `crates/leanvm/rec/tests/pipeline.rs` |
| The one run of that test with leanPCS's allocator setting was stopped by the disk guard before the second proof was finished | ran | `logs/leanpcs-real_end_to_end-128.default-allocator.txt` |
| The allocator setting is why | inferred | one run each way; the allocator's documented behaviour (leanPCS `crates/vendor/leanvm-c445e3d5/bench/src/allocator.rs`) |
| 31,212 gas at 128 signatures and 35,452 at 400 | ran | `logs/leanpcs-real_gas.txt` |
| leanPCS's prover takes 2.29 s and 15.6 GB on its server; its second proof 0.74 s and openings 0.51 s | read | leanPCS `AGENTS.md`, `docs/PERF_PROVER.md` |
| Programs other than leanPCS's own go through the route | ran | the three pool programs and the hash chains in the rows below; `src/leanpcs/pool_recursion.rs` calls only leanPCS's public functions |
| Nothing but one constant ties leanPCS's provers and contract generator to its own program | read | leanPCS `crates/leanvm/rec/tests/pipeline.rs`, `crates/leanvm/statement/src/shapes.rs` (`PROGRAM_IV`) |
| Each program accepts exactly the witnesses the dedicated circuit accepts, on 158 cases | ran | `logs/check-*.txt`; the verdicts in `src/fixtures/*.txt` are the dedicated circuits' |
| The test cases are the ones the dedicated circuits produce | ran | `reproduce.sh` with `FIXTURES=1` compares them; `logs/build-fixtures.log` |
| Bad advice is refused, 38 of 38 | ran | `logs/check-bad-advice.txt` |
| Removing one of 13 checks is noticed by the tests in 9 cases and not in 4 | ran | `logs/mutation.txt` |
| Row counts and instruction counts of each program, the same for every accepted case | ran | `logs/check-*.txt` |
| First proof: times, sizes, Rust verification, flipped bytes refused | ran | `logs/*.circuit.txt`, `logs/*.full*.txt` |
| Second proof's circuit: 2^24 positions, about 85% used, holds on the first proof | ran | the same logs |
| Second proof, its openings, Rust verification, the contract's acceptance and refusals, 577 B, 27,021 gas, 7 claims, for the three statements | ran | `logs/privacy-pools-32-32.fixture*.full*.txt`, `logs/railgun-2x2-16.fixture1.full.txt`, `logs/railgun-1x2-16.fixture1.full.txt` |
| Every run that made the second proof swapped out; footprint 10.39 GiB | ran | the same logs; `results.json`, `runs` |
| Gas and positions for hash chains of 65 to 4,096 permutations | ran | `logs/synthetic-*.circuit.txt` |
| The second proof's circuit is 97.8% and 99.4% full at 128 and 400 signatures | read | leanPCS `docs/leanvm/rec/SPEC-REC.md` |
| The dedicated circuit's figures | ran, in `../circuits` | `../circuits/results.json` |
| The hash table needs at least 65 rows; the contract binds heights, not row counts | read | leanPCS `crates/leanvm/univariate/src/verifier.rs` (`Shape::validate`), `src/contract.rs` (`shape_bytes`) |
| The program is bound by a setup commitment computed from its bytecode | read | leanPCS `crates/leanvm/univariate/src/prover/columns.rs` (`setup_polys`), `src/contract.rs` (`contract_iv`) |
| The route has no zero-knowledge design | read | leanPCS `docs/leanvm/rec/SPEC-REC.md` §2.1; `AGENTS.md`, "Security notes" |
| Machine-checked bounds are at the reference shape; other shapes are modelled | read | leanPCS `AGENTS.md`, `docs/leanvm/univariate/KECCAK.md`, "What remains" |
| The first proof's tables are 2^20, 2^22 and 2^18 words for the pool statements | ran | `logs/*.circuit.txt`, the lines "first proof, table" |
| The first proof's capacity is about 2^16 permutations; an XMSS signature is about 138 | read | leanPCS `docs/leanvm/univariate/KECCAK.md` |
| A leanSPHINCS signature is about 920 permutations | inferred | leanVM `README.md` at `652b0d5b7`, read on 2026-12-23: 500 signatures, 2^18.818 `KECCAK` rows |
| A leanSPHINCS check would fit a RAILGUN program | inferred | the capacity and the leanSPHINCS figure above |
| A clean run of the second proof is not possible on this laptop while it is in use | inferred | the footprint against 16 GB; six heavy runs, none clean |
| leanPCS's `pipeline` test would not fit this machine | inferred | its documented 15.6 GB; the lighter test's swap-out |
| The draft pricing of 63,328 gas | inferred | leanPCS's formula on the measured sizes (`draft_model_gas` in the logs) |
