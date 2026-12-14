// Research code for pq-privacy-pools/recursion, for a leanVM tree at commit 9d50c92a3
// (https://github.com/leanEthereum/leanVM, MIT OR Apache-2.0). Synthetic inputs only. Not audited.
//! Run the Privacy Pools withdrawal and the RAILGUN transfer as leanVM programs (`../programs`, written by
//! `../gen_privacy_pools.py` and `../gen_railgun.py`) on the test cases that the dedicated circuits decided
//! (`../../fixtures`), and write the execution trace of one case for the leanPCS provers.
//!
//! ```text
//! pool-trace check  <programs dir> <cases file>            every case: the program runs exactly on the accepted ones
//! pool-trace dump   <programs dir> <cases file> <case>     with LEANVM_TRACE_DUMP=<dir>: write the case's trace
//! pool-trace native <programs dir> <cases file> <case>     leanVM's own prover and verifier on the case
//! pool-trace synthetic <permutations>                      with LEANVM_TRACE_DUMP=<dir>: the trace of a hash chain
//! pool-trace hints  <programs dir> <cases file> <case>     bad advice on an accepted case: every one is refused
//! ```
//!
//! `hints` is about the values the prover gives the program besides the witness (bits, inverses, lanes). The
//! program must pin every one of them. Each entry of [`BAD_ADVICE`] changes one such value in the advice of an
//! accepted case and must leave the program without an execution.
//!
//! `synthetic` is not a pool statement. It is a chain of that many hash instructions, each one Keccak-f
//! permutation, with no public input, to see how the provers' cost moves with the amount of hashing alone.
//!
//! Three things have to agree on every case, and `check` fails if they do not:
//!
//! 1. the dedicated circuit's verdict, read from the cases file;
//! 2. a reference of the statement written here with the `sha3` crate's Keccak-256, outside any prover;
//! 3. whether the leanVM interpreter finds an execution of the program for the public input `y`.
use std::collections::HashMap;
use std::time::Instant;

use lean_compiler::{compile, compile_without_filler, parse};
use leanvm_core::cpu::{Program, Stats, prove, verify};
use primitives::field::F192;
use sha3::{Digest, Keccak256};

type Word = [u8; 32];

fn keccak(parts: &[&[u8]]) -> Word {
    let mut hasher = Keccak256::new();
    for part in parts {
        hasher.update(part);
    }
    hasher.finalize().into()
}

fn word_of(value: u128) -> Word {
    let mut word = [0; 32];
    word[16..].copy_from_slice(&value.to_be_bytes());
    word
}

fn unhex(text: &str) -> Word {
    assert_eq!(text.len(), 64, "a 32-byte word in hex");
    std::array::from_fn(|i| u8::from_str_radix(&text[2 * i..2 * i + 2], 16).expect("hex"))
}

struct PathIn {
    index: u64,
    declared_depth: u8,
    siblings: Vec<Word>,
}

struct Case {
    name: String,
    /// The statement the contract computes from the claimed public signals.
    y: Word,
    root: Word,
    /// Whether the dedicated circuit reaches that statement on this witness.
    accepted: bool,
    witness: Statement,
}

enum Statement {
    PrivacyPools(Withdrawal),
    Railgun(Transfer),
}

struct Withdrawal {
    withdrawn_value: u128,
    existing_value: u128,
    context: Word,
    label: Word,
    existing_nullifier: Word,
    existing_secret: Word,
    new_nullifier: Word,
    new_secret: Word,
    state: PathIn,
    asp: PathIn,
}

struct Input {
    random: Word,
    value: Word,
    leaf_index: u64,
    path: Vec<Word>,
}

struct Transfer {
    token: Word,
    spending_key: Word,
    nullifying_key: Word,
    bound_params_hash: Word,
    inputs: Vec<Input>,
    /// Each output's note public key and value.
    outputs: Vec<(Word, u128)>,
}

fn cases(path: &str) -> Vec<Case> {
    let text = std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{path}: {e}"));
    let mut out = Vec::new();
    for block in text.split("\n\n").filter(|b| !b.trim().is_empty()) {
        let fields: HashMap<&str, &str> =
            block.lines().map(|l| l.split_once(' ').unwrap_or((l, ""))).collect();
        let get = |key: &str| *fields.get(key).unwrap_or_else(|| panic!("a case has no `{key}`"));
        let number = |key: &str| -> usize { get(key).parse().unwrap_or_else(|_| panic!("`{key}` is a number")) };
        let words = |key: &str| -> Vec<Word> { get(key).split_whitespace().map(unhex).collect() };
        let witness = match get("kind") {
            "privacy-pools" => {
                let path = |tag: &str| PathIn {
                    index: get(&format!("{tag}_index")).parse().expect("an index"),
                    declared_depth: get(&format!("{tag}_declared_depth")).parse().expect("a depth"),
                    siblings: words(&format!("{tag}_siblings")),
                };
                let w = Withdrawal {
                    withdrawn_value: get("withdrawn_value").parse().expect("a value"),
                    existing_value: get("existing_value").parse().expect("a value"),
                    context: unhex(get("context")),
                    label: unhex(get("label")),
                    existing_nullifier: unhex(get("existing_nullifier")),
                    existing_secret: unhex(get("existing_secret")),
                    new_nullifier: unhex(get("new_nullifier")),
                    new_secret: unhex(get("new_secret")),
                    state: path("state"),
                    asp: path("asp"),
                };
                assert_eq!((w.state.siblings.len(), w.asp.siblings.len()), (number("state_depth"), number("asp_depth")));
                Statement::PrivacyPools(w)
            }
            "railgun" => {
                let t = Transfer {
                    token: unhex(get("token")),
                    spending_key: unhex(get("spending_key")),
                    nullifying_key: unhex(get("nullifying_key")),
                    bound_params_hash: unhex(get("bound_params_hash")),
                    inputs: (0..number("inputs"))
                        .map(|k| Input {
                            random: unhex(get(&format!("input_{k}_random"))),
                            value: unhex(get(&format!("input_{k}_value"))),
                            leaf_index: get(&format!("input_{k}_leaf_index")).parse().expect("an index"),
                            path: words(&format!("input_{k}_path")),
                        })
                        .collect(),
                    outputs: (0..number("outputs"))
                        .map(|k| {
                            (
                                unhex(get(&format!("output_{k}_npk"))),
                                get(&format!("output_{k}_value")).parse().expect("a value"),
                            )
                        })
                        .collect(),
                };
                assert!(t.inputs.iter().all(|i| i.path.len() == number("depth")));
                Statement::Railgun(t)
            }
            other => panic!("kind {other}"),
        };
        out.push(Case {
            name: get("case").to_string(),
            y: unhex(get("y")),
            root: unhex(get("root")),
            accepted: match get("verdict") {
                "accept" => true,
                "reject" => false,
                other => panic!("verdict {other}"),
            },
            witness,
        });
    }
    out
}

/// The existing value as the statement takes it: the remaining value (the low 128 bits of the difference) plus
/// the withdrawn value, over the integers, so up to 129 bits.
fn existing_word(remaining: u128, withdrawn: u128) -> Word {
    let (low, carry) = remaining.overflowing_add(withdrawn);
    let mut word = word_of(low);
    word[15] = carry as u8;
    word
}

/// The root of a lean incremental Merkle tree's path: a level keeps the node where its sibling is zero.
fn lean_root(leaf: &Word, index: u64, siblings: &[Word]) -> Word {
    siblings.iter().enumerate().fold(*leaf, |node, (level, sibling)| {
        if *sibling == [0; 32] {
            node
        } else if (index >> level) & 1 == 1 {
            keccak(&[sibling, &node])
        } else {
            keccak(&[&node, sibling])
        }
    })
}

/// The root of a fixed-depth path.
fn fixed_root(leaf: &Word, index: u64, siblings: &[Word]) -> Word {
    siblings.iter().enumerate().fold(*leaf, |node, (level, sibling)| {
        if (index >> level) & 1 == 1 { keccak(&[sibling, &node]) } else { keccak(&[&node, sibling]) }
    })
}

/// The statement, outside any prover: the public value `y` this witness reaches and its root, or the check that
/// fails.
fn reference(c: &Case) -> Result<(Word, Word), &'static str> {
    match &c.witness {
        Statement::PrivacyPools(w) => reference_privacy_pools(w),
        Statement::Railgun(t) => reference_railgun(t),
    }
}

fn reference_railgun(t: &Transfer) -> Result<(Word, Word), &'static str> {
    let depth = t.inputs[0].path.len();
    let public_key = keccak(&[&t.spending_key]);
    let master_public_key = keccak(&[&public_key, &t.nullifying_key]);
    let (mut root, mut nullifiers, mut sum_in) = (None, Vec::new(), Some(0u128));
    for input in &t.inputs {
        // The circuit takes `depth` bits of the leaf index.
        let index = input.leaf_index & ((1u64 << depth) - 1);
        nullifiers.push(keccak(&[&t.nullifying_key, &word_of(index as u128)]));
        let note_public_key = keccak(&[&master_public_key, &input.random]);
        let commitment = keccak(&[&note_public_key, &t.token, &input.value]);
        let reached = fixed_root(&commitment, index, &input.path);
        if *root.get_or_insert(reached) != reached {
            return Err("an input's path does not reach the first input's root");
        }
        // An input value of 2^128 or more cannot balance outputs below 2^120.
        let low = u128::from_be_bytes(input.value[16..].try_into().unwrap());
        sum_in = if input.value[..16] == [0; 16] { sum_in.and_then(|s| s.checked_add(low)) } else { None };
    }
    // The circuit takes the low 120 bits of an output's value.
    let outputs: Vec<(Word, u128)> = t.outputs.iter().map(|(npk, value)| (*npk, value & ((1 << 120) - 1))).collect();
    if sum_in != Some(outputs.iter().map(|(_, value)| value).sum()) {
        return Err("the input values and the output values have different sums");
    }
    let root = root.expect("an input");
    let mut message = [root, t.bound_params_hash].concat();
    message.extend(nullifiers.concat());
    for (npk, value) in &outputs {
        message.extend(keccak(&[npk, &t.token, &word_of(*value)]));
    }
    message.push(0);
    Ok((keccak(&[&message]), root))
}

fn reference_privacy_pools(c: &Withdrawal) -> Result<(Word, Word), &'static str> {
    let remaining = c.existing_value.wrapping_sub(c.withdrawn_value);
    let existing = existing_word(remaining, c.withdrawn_value);
    let nullifier_hash = keccak(&[&c.existing_nullifier]);
    let precommitment = keccak(&[&c.existing_nullifier, &c.existing_secret]);
    let commitment = keccak(&[&existing, &c.label, &precommitment]);
    let state_root = lean_root(&commitment, c.state.index, &c.state.siblings);
    let asp_root = lean_root(&c.label, c.asp.index, &c.asp.siblings);
    let (state_depth, asp_depth) = (c.state.declared_depth & 63, c.asp.declared_depth & 63);
    if state_depth as usize > c.state.siblings.len() || asp_depth as usize > c.asp.siblings.len() {
        return Err("a declared depth is above the maximum");
    }
    if c.existing_nullifier == c.new_nullifier {
        return Err("the new nullifier is the existing one");
    }
    let new_precommitment = keccak(&[&c.new_nullifier, &c.new_secret]);
    let new_commitment = keccak(&[&word_of(remaining), &c.label, &new_precommitment]);
    let y = keccak(&[
        &new_commitment,
        &nullifier_hash,
        &word_of(c.withdrawn_value),
        &state_root,
        &word_of(state_depth as u128),
        &asp_root,
        &word_of(asp_depth as u128),
        &c.context,
        &[0],
    ]);
    Ok((y, state_root))
}

/// A lane: eight bytes, little-endian.
fn lane(bytes: &[u8]) -> u64 {
    u64::from_le_bytes(bytes.try_into().expect("eight bytes"))
}

/// The two cells of a word: bytes 0 to 15 and bytes 16 to 31, each two lanes.
fn cells(word: &Word) -> [F192; 2] {
    [F192::new(lane(&word[0..8]), lane(&word[8..16]), 0), F192::new(lane(&word[16..24]), lane(&word[24..32]), 0)]
}

fn bit(b: bool) -> F192 {
    F192::new(b as u64, 0, 0)
}

/// What the prover gives the program: one stream a name, one entry a `hint_witness` call, in the program's order.
fn witness(c: &Case) -> HashMap<String, Vec<Vec<F192>>> {
    match &c.witness {
        Statement::PrivacyPools(w) => witness_privacy_pools(w),
        Statement::Railgun(t) => witness_railgun(t),
    }
}

fn witness_railgun(t: &Transfer) -> HashMap<String, Vec<Vec<F192>>> {
    let mut w: HashMap<String, Vec<Vec<F192>>> = HashMap::new();
    let mut push = |name: &str, entry: Vec<F192>| w.entry(name.to_string()).or_default().push(entry);
    push("token", cells(&t.token).to_vec());
    push("spending_key", cells(&t.spending_key).to_vec());
    push("nullifying_key", cells(&t.nullifying_key).to_vec());
    push("bound_params_hash", cells(&t.bound_params_hash).to_vec());
    for input in &t.inputs {
        push("leaf_index_bits", (0..input.path.len()).map(|k| bit((input.leaf_index >> k) & 1 == 1)).collect());
        push("random", cells(&input.random).to_vec());
        let [high, low] = cells(&input.value);
        push("input_value_high", vec![high]);
        push("input_value", vec![low]);
        for element in &input.path {
            push("path_element", cells(element).to_vec());
        }
    }
    for (npk, value) in &t.outputs {
        push("output_npk", cells(npk).to_vec());
        push("output_value", vec![cells(&word_of(value & ((1 << 120) - 1)))[1]]);
    }
    w
}

fn witness_privacy_pools(c: &Withdrawal) -> HashMap<String, Vec<Vec<F192>>> {
    let mut w: HashMap<String, Vec<Vec<F192>>> = HashMap::new();
    let mut push = |name: &str, entry: Vec<F192>| w.entry(name.to_string()).or_default().push(entry);
    let remaining = c.existing_value.wrapping_sub(c.withdrawn_value);
    push("withdrawn_value", vec![cells(&word_of(c.withdrawn_value))[1]]);
    push("remaining_value", vec![cells(&word_of(remaining))[1]]);
    push("label", cells(&c.label).to_vec());
    push("existing_nullifier", cells(&c.existing_nullifier).to_vec());
    push("existing_secret", cells(&c.existing_secret).to_vec());
    push("new_nullifier", cells(&c.new_nullifier).to_vec());
    push("new_secret", cells(&c.new_secret).to_vec());
    push("context_lanes", (0..4).map(|j| F192::new(lane(&c.context[8 * j..8 * j + 8]), 0, 0)).collect());
    for path in [&c.state, &c.asp] {
        for (level, sibling) in path.siblings.iter().enumerate() {
            push("index_bit", vec![bit((path.index >> level) & 1 == 1)]);
            let cells = cells(sibling);
            push("sibling", cells.to_vec());
            for cell in cells {
                push("inverse", vec![if cell == F192::ZERO { F192::ZERO } else { cell.inv() }]);
            }
        }
    }
    push("state_depth_bits", (0..6).map(|j| bit((c.state.declared_depth >> j) & 1 == 1)).collect());
    push("asp_depth_bits", (0..6).map(|j| bit((c.asp.declared_depth >> j) & 1 == 1)).collect());
    // The cell in which the two nullifiers differ: the first if it does, else the second.
    push("differing_cell", vec![bit(c.existing_nullifier[..16] == c.new_nullifier[..16])]);
    w
}

/// Advice a cheating prover might give: a stream, the entry and the value in it to change, what to XOR into the
/// value, and what the change tries. `F192::new(2, 0, 0)` turns a bit into a value that is neither 0 nor 1, and
/// `F192::new(0, 0, 1)` puts a cell outside the 128 bits a word's half may hold, or a lane outside its 64 bits.
const BAD_ADVICE: &[(&str, usize, usize, [u64; 3], &str)] = &[
    ("index_bit", 3, 0, [2, 0, 0], "a bit of the leaf index that is neither 0 nor 1"),
    ("inverse", 0, 0, [0, 0, 0], "the inverse of a nonzero sibling cell given as zero, to skip its level"),
    ("inverse", 5, 0, [1, 0, 0], "a wrong inverse of a sibling cell"),
    ("sibling", 2, 1, [0, 0, 1], "a sibling cell outside 128 bits"),
    ("context_lanes", 0, 0, [0, 0, 1], "a lane of the context outside 64 bits, to change the lane beside it"),
    ("context_lanes", 0, 3, [0, 1, 0], "the last lane of the context outside 64 bits, to change the padding beside it"),
    ("state_depth_bits", 0, 0, [2, 0, 0], "a bit of the declared state depth that is neither 0 nor 1"),
    ("asp_depth_bits", 0, 5, [2, 0, 0], "a bit of the declared association-set depth that is neither 0 nor 1"),
    ("differing_cell", 0, 0, [2, 0, 0], "a choice of the differing nullifier cell that is neither 0 nor 1"),
    ("withdrawn_value", 0, 0, [0, 0, 1], "a withdrawn value outside 128 bits"),
    ("remaining_value", 0, 0, [0, 0, 1], "a remaining value outside 128 bits"),
    ("label", 0, 0, [0, 0, 1], "a label cell outside 128 bits"),
    ("leaf_index_bits", 0, 1, [2, 0, 0], "a bit of the leaf index that is neither 0 nor 1"),
    ("path_element", 4, 0, [0, 0, 1], "a path element cell outside 128 bits"),
    ("input_value", 0, 0, [0, 0, 1], "an input value outside 128 bits"),
    ("input_value_high", 0, 0, [1, 0, 0], "an input value of 2^128 or more"),
    // Bit 120 of the integer is bit 0 of byte 16 of its word: the lowest bit of the cell's first lane.
    ("output_value", 1, 0, [1, 0, 0], "an output value with bit 120 set"),
    ("token", 0, 1, [0, 0, 1], "a token cell outside 128 bits"),
    ("bound_params_hash", 0, 0, [0, 0, 1], "a cell of the bound parameters' hash outside 128 bits"),
];

fn hints(dir: &str, file: &str, name: &str) {
    let all = cases(file);
    let c = find(&all, name);
    assert!(c.accepted, "the case must be an accepted one");
    let honest = witness(c);
    program(dir, c, false).execute(cells(&c.y)).expect("the honest advice runs");
    let (mut tried, mut refused) = (0, 0);
    for &(stream, entry, at, change, what) in BAD_ADVICE {
        let Some(entries) = honest.get(stream) else { continue };
        // The inverse given for a zero cell is multiplied by zero and constrains nothing, by design: take the
        // first nonzero cell from `entry` on.
        let entry = if stream == "inverse" {
            (entry..entries.len()).find(|&k| entries[k][0] != F192::ZERO).expect("a nonzero sibling cell")
        } else {
            entry
        };
        let mut bad = honest.clone();
        let value = &mut bad.get_mut(stream).unwrap()[entry][at];
        // A zero change stands for "replace by zero".
        *value = if change == [0, 0, 0] { F192::ZERO } else { *value + F192::new(change[0], change[1], change[2]) };
        assert_ne!(*value, entries[entry][at], "{stream}: the advice is changed");
        let mut program = program(dir, c, false);
        for (name, entries) in bad {
            program.set_witness(name, entries);
        }
        let run = program.execute(cells(&c.y));
        tried += 1;
        refused += run.is_err() as usize;
        println!(
            "ADVICE case={} stream={stream} entry={entry} value={at} program={} what=\"{what}\" {}",
            c.name,
            if run.is_err() { "reject" } else { "ACCEPT" },
            match run {
                Err(e) => format!("fault=\"{e}\""),
                Ok(_) => String::new(),
            }
        );
    }
    println!("SUMMARY case={} bad_advice_tried={tried} refused={refused}", c.name);
    assert_eq!(tried, refused, "the program runs on bad advice");
}

fn program(dir: &str, c: &Case, filler: bool) -> Program {
    let path = match &c.witness {
        Statement::PrivacyPools(w) => {
            format!("{dir}/privacy_pools_{}_{}.py", w.state.siblings.len(), w.asp.siblings.len())
        }
        Statement::Railgun(t) => {
            format!("{dir}/railgun_{}_{}_{}.py", t.inputs.len(), t.outputs.len(), t.inputs[0].path.len())
        }
    };
    let source = std::fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}"));
    let ast = parse(&source).unwrap_or_else(|e| panic!("{path}: {e}"));
    let mut program = if filler { compile(&ast) } else { compile_without_filler(&ast) };
    for (name, entries) in witness(c) {
        program.set_witness(name, entries);
    }
    program
}

fn rows(counts: &[usize]) -> String {
    Stats::TABLES.iter().zip(counts).map(|(name, n)| format!("{name}={n}")).collect::<Vec<_>>().join(",")
}

fn check(dir: &str, file: &str) {
    let all = cases(file);
    let mut failures = 0;
    for c in &all {
        // The reference: the witness passes the checks and reaches the contract's y.
        let reference = reference(c);
        let by_reference = matches!(reference, Ok((y, _)) if y == c.y);
        if let Ok((y, root)) = reference
            && y == c.y
        {
            assert_eq!(root, c.root, "{}: y binds the state root", c.name);
        }
        // The program, for the public input y.
        let run = program(dir, c, false).execute(cells(&c.y));
        let (by_program, detail) = match &run {
            Ok(e) => {
                assert!(e.unconstrained_reads.is_empty(), "{}: the run reads cells nothing wrote", c.name);
                (true, format!("rows={} cycles={} memory_cells={}", rows(&e.base_counts), e.cycles, e.mem_used))
            }
            Err(e) => (false, format!("fault=\"{e}\"")),
        };
        let agree = c.accepted == by_reference && c.accepted == by_program;
        failures += !agree as usize;
        let word = |b: bool| if b { "accept" } else { "reject" };
        println!(
            "CASE {} circuit={} reference={}{} program={} {} {detail}",
            c.name,
            word(c.accepted),
            word(by_reference),
            match reference {
                Err(why) => format!("(\"{why}\")"),
                Ok(_) => String::new(),
            },
            word(by_program),
            if agree { "AGREE" } else { "DISAGREE" },
        );
    }
    let accepted = all.iter().filter(|c| c.accepted).count();
    println!(
        "SUMMARY cases={} accepted={accepted} rejected={} disagreements={failures}",
        all.len(),
        all.len() - accepted
    );
    assert_eq!(failures, 0, "the program, the reference and the circuit disagree on a case");
}

fn find<'a>(all: &'a [Case], name: &str) -> &'a Case {
    all.iter().find(|c| c.name == name).unwrap_or_else(|| panic!("no case {name}"))
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.iter().map(String::as_str).collect::<Vec<_>>().as_slice() {
        ["check", dir, file] => check(dir, file),
        ["hints", dir, file, name] => hints(dir, file, name),
        ["dump", dir, file, name] => {
            assert!(std::env::var_os("LEANVM_TRACE_DUMP").is_some(), "set LEANVM_TRACE_DUMP to the trace's directory");
            let all = cases(file);
            let c = find(&all, name);
            // With LEANVM_TRACE_DUMP set, the patched `prove` writes the run without its fill blocks and exits.
            let _ = prove(&program(dir, c, true), cells(&c.y), 1);
            unreachable!("the trace dump exits the process");
        }
        ["native", dir, file, name] => {
            assert!(std::env::var_os("LEANVM_TRACE_DUMP").is_none(), "unset LEANVM_TRACE_DUMP");
            let all = cases(file);
            let c = find(&all, name);
            let program = program(dir, c, true);
            let public = cells(&c.y);
            let start = Instant::now();
            let (proof, stats) = prove(&program, public, 1).expect("leanVM's own prover");
            let proving = start.elapsed().as_secs_f64();
            let start = Instant::now();
            verify(&program, &public, &proof).expect("leanVM's own verifier");
            let verifying = start.elapsed().as_secs_f64();
            println!(
                "NATIVE case={} rows={} cycles_with_fill={} log_memory={} memory_cells={} bytecode={} committed_words={} prove_s={proving:.3} verify_s={verifying:.4}",
                c.name,
                rows(&stats.base_counts),
                stats.cycles,
                stats.log_mem,
                stats.mem_used,
                stats.bytecode,
                stats.committed,
            );
        }
        ["synthetic", count] => {
            assert!(std::env::var_os("LEANVM_TRACE_DUMP").is_some(), "set LEANVM_TRACE_DUMP to the trace's directory");
            let n: usize = count.parse().expect("a number of permutations");
            // leanVM's own test program `hash_heap_chain.py` with `n` steps: value k is the hash of value k - 1
            // with itself, two cells a value. Nothing is published: the public input is zero.
            let source = format!(
                "def main():\n    buf = HeapBuf({size})\n    buf[1] = 5\n    buf[GEN] = 7\n    \
                 for i in mul_range(1, GEN ** {n}):\n        b = i * i\n        \
                 sha3(buf[b:b + 2], buf[b:b + 2], buf[b * GEN ** 2:b * GEN ** 2 + 2])\n    return\n",
                size = 2 * n + 2
            );
            let program = compile(&parse(&source).expect("the chain parses"));
            let _ = prove(&program, [F192::ZERO; 2], 1);
            unreachable!("the trace dump exits the process");
        }
        _ => panic!(
            "pool-trace check <programs> <cases> | dump <programs> <cases> <case> | native <programs> <cases> <case> | synthetic <permutations> | hints <programs> <cases> <case>"
        ),
    }
}
