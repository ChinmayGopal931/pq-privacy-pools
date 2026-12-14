// Research code for pq-privacy-pools/recursion. It is an example for the patched leanPCS checkout that
// ../../circuits/build.sh makes (leanEthereum/leanPCS 0539959, MIT OR Apache-2.0), and it uses that checkout's
// `quotient::pools` module unchanged. Synthetic inputs only. Not audited.
//! Write test cases for the Privacy Pools withdrawal and the RAILGUN transfer as plain text, with the verdict of
//! the dedicated circuits.
//!
//! Each case is a witness, the public signals a prover claims, and the two values that the dedicated circuit in
//! `quotient::pools` decides: the statement `(y, root)` the contract would compute from the claimed signals, and
//! whether the circuit reaches that statement on this witness (`verdict accept`) or not (`verdict reject`). The
//! verdict is the circuit's own: `build(&w).evaluate() == claimed.statement()`.
//!
//! The leanVM programs of ../leanvm are tested against these cases: each must run on exactly the accepted ones.
//!
//! ```text
//! pool_fixtures privacy-pools            the small cases (trees of depth 5 and 2)
//! pool_fixtures privacy-pools-full       the cases at depths 32 and 32, fixtures 1 to 3 of `pool_proofs`
//! pool_fixtures railgun                  the small cases (a tree of depth 4, and of depth 2)
//! pool_fixtures railgun-full             the cases at depth 16, 2 x 2 and 1 x 2, fixtures 1 to 3 of `pool_proofs`
//! ```
use primitives::test_rng::Rng;
use quotient::pools::privacy_pools::{Path, Public, Withdrawal, build, commitment, sample};
use quotient::pools::railgun;
use quotient::pools::trees::{FixedTree, LeanTree};
use quotient::pools::{Word, h, word_of};

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn emit(name: &str, w: &Withdrawal, claimed: &Public) {
    let statement = claimed.statement();
    // The circuit's verdict. `evaluate` also checks that the witness fills the circuit.
    let reached = build(w).evaluate();
    let verdict = if reached == statement { "accept" } else { "reject" };
    println!("case {name}");
    println!("kind privacy-pools");
    println!("state_depth {}", w.state.siblings.len());
    println!("asp_depth {}", w.asp.siblings.len());
    println!("withdrawn_value {}", w.withdrawn_value);
    println!("existing_value {}", w.existing_value);
    println!("context {}", hex(&w.context));
    println!("label {}", hex(&w.label));
    println!("existing_nullifier {}", hex(&w.existing_nullifier));
    println!("existing_secret {}", hex(&w.existing_secret));
    println!("new_nullifier {}", hex(&w.new_nullifier));
    println!("new_secret {}", hex(&w.new_secret));
    for (tag, path) in [("state", &w.state), ("asp", &w.asp)] {
        println!("{tag}_index {}", path.index);
        println!("{tag}_declared_depth {}", path.declared_depth);
        println!("{tag}_siblings {}", path.siblings.iter().map(|s| hex(s)).collect::<Vec<_>>().join(" "));
    }
    let signals = [
        claimed.new_commitment_hash,
        claimed.existing_nullifier_hash,
        claimed.withdrawn_value,
        claimed.state_root,
        claimed.state_tree_depth,
        claimed.asp_root,
        claimed.asp_tree_depth,
        claimed.context,
    ];
    println!("claimed {}", signals.iter().map(|s| hex(s)).collect::<Vec<_>>().join(" "));
    println!("y {}", hex(&statement.y));
    println!("root {}", hex(&statement.root));
    println!("reached_y {}", hex(&reached.y));
    println!("reached_root {}", hex(&reached.root));
    println!("verdict {verdict}");
    println!();
}

/// The fixture of the circuit's own tests (`privacy_pools::tests::fixture`): real lean trees, the withdrawal's
/// commitment at `state_at` of `state_leaves`, its label at `asp_at` of `asp_leaves`, a circuit of `depth` levels.
fn fixture(depth: usize, state_leaves: usize, state_at: usize, asp_leaves: usize, asp_at: usize) -> Withdrawal {
    let mut rng = Rng::new(0x0b0e + (state_leaves * 64 + asp_leaves) as u64);
    let mut w = sample(depth, depth, || rng.next_u64());
    let mut place = |leaves: usize, at: usize, leaf: Word| {
        let mut all: Vec<Word> = (0..leaves).map(|_| std::array::from_fn(|_| rng.next_u64() as u8)).collect();
        all[at] = leaf;
        let tree = LeanTree::new(&all);
        let proof = tree.proof(at);
        let mut siblings = proof.siblings;
        siblings.resize(depth, [0; 32]);
        Path { siblings, index: proof.index, declared_depth: tree.depth() as u8 }
    };
    let state = place(state_leaves, state_at, w.existing_commitment());
    let asp = place(asp_leaves, asp_at, w.label);
    w.state = state;
    w.asp = asp;
    w
}

/// The bad cases of the circuit's unit tests and of `pool_proofs reject`, on `w`, a valid withdrawal whose two
/// circuits have `depth` levels.
fn bad_cases(prefix: &str, depth: usize, w: &Withdrawal) {
    let honest = w.public();
    let with = |change: &dyn Fn(&mut Withdrawal)| {
        let mut bad = w.clone();
        change(&mut bad);
        bad
    };
    let claim = |change: &dyn Fn(&mut Public)| {
        let mut claimed = honest.clone();
        change(&mut claimed);
        claimed
    };
    let top = depth - 1;
    // A wrong Merkle path, against the signals of the honest withdrawal.
    emit(&format!("{prefix}/path-state-sibling"), &with(&|b| b.state.siblings[top.min(1)][0] ^= 1), &honest);
    emit(&format!("{prefix}/path-state-side"), &with(&|b| b.state.index ^= 1 << top.min(1)), &honest);
    emit(&format!("{prefix}/path-commitment-not-in-tree"), &with(&|b| b.existing_secret[0] ^= 1), &honest);
    emit(&format!("{prefix}/path-state-sibling-zeroed"), &with(&|b| b.state.siblings[0] = [0; 32]), &honest);
    emit(&format!("{prefix}/path-asp-sibling"), &with(&|b| b.asp.siblings[top.min(2)][31] ^= 1), &honest);
    emit(&format!("{prefix}/path-asp-side"), &with(&|b| b.asp.index ^= 1), &honest);
    emit(&format!("{prefix}/path-other-label"), &with(&|b| b.label[5] ^= 1), &honest);
    // The same wrong paths with the signals the bad witness itself reaches: the proof is then of a root that is
    // not the tree's, which the contract's list of known roots refuses, not the circuit. Recorded so that the
    // two routes are seen to agree on this too.
    let bad = with(&|b| b.state.siblings[top.min(1)][0] ^= 1);
    emit(&format!("{prefix}/path-state-sibling-own-signals"), &bad, &bad.public());
    // A wrong nullifier.
    emit(&format!("{prefix}/nullifier-claimed-hash"), w, &claim(&|c| c.existing_nullifier_hash[0] ^= 1));
    emit(&format!("{prefix}/nullifier-other-in-witness"), &with(&|b| b.existing_nullifier[0] ^= 1), &honest);
    let bad = with(&|b| b.new_nullifier = b.existing_nullifier);
    emit(&format!("{prefix}/nullifier-reused"), &bad, &bad.public());
    // A wrong amount.
    let bad = with(&|b| b.withdrawn_value = b.existing_value + 1);
    emit(&format!("{prefix}/amount-more-than-held-own-signals"), &bad, &bad.public());
    emit(&format!("{prefix}/amount-more-than-held"), &bad, &honest);
    emit(&format!("{prefix}/amount-claimed-above-128-bits"), w, &claim(&|c| c.withdrawn_value[15] = 1));
    let more = word_of(w.withdrawn_value + 1);
    emit(&format!("{prefix}/amount-claimed-other-value"), w, &claim(&|c| c.withdrawn_value = more));
    let keeps = commitment(&word_of(w.existing_value), &w.label, &w.new_nullifier, &w.new_secret);
    emit(&format!("{prefix}/amount-new-commitment-keeps-all"), w, &claim(&|c| c.new_commitment_hash = keeps));
    emit(&format!("{prefix}/amount-other-existing-value"), &with(&|b| b.existing_value += 1), &honest);
    // A declared depth above the maximum, with the signals the witness reaches.
    let d = depth as u8;
    for (state, asp) in [(d + 1, d.saturating_sub(1)), (d.saturating_sub(1), 63), (d + 1, d + 1)] {
        let bad = with(&|b| (b.state.declared_depth, b.asp.declared_depth) = (state, asp));
        emit(&format!("{prefix}/depth-declared-{state}-{asp}"), &bad, &bad.public());
    }
    // Any declared depth up to the maximum passes, as in the original.
    let odd = with(&|b| (b.state.declared_depth, b.asp.declared_depth) = (0, d));
    emit(&format!("{prefix}/depth-declared-0-{d}-accepted"), &odd, &odd.public());
    // Each of the eight public signals changed.
    for field in 0..8 {
        let claimed = claim(&|c| {
            let words = [
                &mut c.new_commitment_hash,
                &mut c.existing_nullifier_hash,
                &mut c.withdrawn_value,
                &mut c.state_root,
                &mut c.state_tree_depth,
                &mut c.asp_root,
                &mut c.asp_tree_depth,
                &mut c.context,
            ];
            words.into_iter().nth(field).unwrap()[31] ^= 2;
        });
        emit(&format!("{prefix}/signal-{field}-changed"), w, &claimed);
    }
}

fn emit_railgun(name: &str, t: &railgun::Transfer, claimed: &railgun::Public) {
    let statement = claimed.statement();
    let reached = railgun::build(t).evaluate();
    let verdict = if reached == statement { "accept" } else { "reject" };
    println!("case {name}");
    println!("kind railgun");
    println!("inputs {}", t.inputs.len());
    println!("outputs {}", t.outputs.len());
    println!("depth {}", t.inputs[0].path_elements.len());
    println!("token {}", hex(&t.token));
    println!("spending_key {}", hex(&t.spending_key));
    println!("nullifying_key {}", hex(&t.nullifying_key));
    println!("bound_params_hash {}", hex(&t.bound_params_hash));
    for (k, input) in t.inputs.iter().enumerate() {
        println!("input_{k}_random {}", hex(&input.random));
        println!("input_{k}_value {}", hex(&input.value));
        println!("input_{k}_leaf_index {}", input.leaf_index);
        println!("input_{k}_path {}", input.path_elements.iter().map(|s| hex(s)).collect::<Vec<_>>().join(" "));
    }
    for (k, output) in t.outputs.iter().enumerate() {
        println!("output_{k}_npk {}", hex(&output.npk));
        println!("output_{k}_value {}", output.value);
    }
    let mut signals = vec![claimed.merkle_root, claimed.bound_params_hash];
    signals.extend(&claimed.nullifiers);
    signals.extend(&claimed.commitments_out);
    println!("claimed {}", signals.iter().map(|s| hex(s)).collect::<Vec<_>>().join(" "));
    println!("y {}", hex(&statement.y));
    println!("root {}", hex(&statement.root));
    println!("reached_y {}", hex(&reached.y));
    println!("reached_root {}", hex(&reached.root));
    println!("verdict {verdict}");
    println!();
}

/// The fixture of the circuit's own tests (`railgun::tests::fixture`): a real tree of `depth` levels holding
/// thirteen notes, the transfer's inputs at leaves 9 and 2.
fn railgun_fixture(inputs: usize, outputs: usize, depth: usize) -> railgun::Transfer {
    let mut rng = Rng::new(0x6a11 + (inputs * 16 + outputs) as u64);
    let mut t = railgun::sample(inputs, outputs, depth, || rng.next_u64());
    let mut leaves: Vec<Word> = (0..13).map(|_| std::array::from_fn(|_| rng.next_u64() as u8)).collect();
    let places = [9usize, 2];
    for k in 0..inputs {
        leaves[places[k]] = t.input_commitment(k);
    }
    let tree = FixedTree::new(&leaves, depth, h(&[b"Railgun"]));
    for (k, input) in t.inputs.iter_mut().enumerate() {
        input.leaf_index = places[k] as u64;
        input.path_elements = tree.path(places[k]);
    }
    t
}

/// The bad cases of the circuit's unit tests and of `pool_proofs reject`, on `t`, a valid transfer.
fn railgun_bad_cases(prefix: &str, t: &railgun::Transfer) {
    let honest = t.public();
    let (inputs, outputs) = (t.inputs.len(), t.outputs.len());
    let with = |change: &dyn Fn(&mut railgun::Transfer)| {
        let mut bad = t.clone();
        change(&mut bad);
        bad
    };
    let claim = |change: &dyn Fn(&mut railgun::Public)| {
        let mut claimed = honest.clone();
        change(&mut claimed);
        claimed
    };
    // A wrong Merkle path for the first input, against the signals of the honest transfer.
    emit_railgun(&format!("{prefix}/path-sibling"), &with(&|b| b.inputs[0].path_elements[1][5] ^= 1), &honest);
    emit_railgun(&format!("{prefix}/path-note-not-in-tree"), &with(&|b| b.inputs[0].random[0] ^= 1), &honest);
    emit_railgun(&format!("{prefix}/path-position"), &with(&|b| b.inputs[0].leaf_index ^= 1), &honest);
    // The same wrong sibling with the signals the bad witness reaches. With one input that is a proof of a root
    // that is not the tree's, which the contract's list of known roots refuses, not the circuit.
    let bad = with(&|b| b.inputs[0].path_elements[1][5] ^= 1);
    emit_railgun(&format!("{prefix}/path-sibling-own-signals"), &bad, &bad.public());
    if inputs > 1 {
        // A later input's path that misses the first one's root.
        let bad = with(&|b| b.inputs[1].path_elements[1][0] ^= 1);
        emit_railgun(&format!("{prefix}/path-second-input-sibling"), &bad, &bad.public());
        let bad = with(&|b| b.inputs[1].random[7] ^= 1);
        emit_railgun(&format!("{prefix}/path-second-input-note"), &bad, &bad.public());
    }
    // A wrong nullifier.
    for k in 0..inputs {
        let other = railgun::nullifier(&t.nullifying_key, t.inputs[k].leaf_index ^ 1);
        emit_railgun(&format!("{prefix}/nullifier-{k}-claimed"), t, &claim(&|c| c.nullifiers[k] = other));
    }
    emit_railgun(&format!("{prefix}/nullifier-other-key"), &with(&|b| b.nullifying_key[0] ^= 1), &honest);
    let bad = with(&|b| b.nullifying_key[0] ^= 1);
    emit_railgun(&format!("{prefix}/nullifier-other-key-own-signals"), &bad, &bad.public());
    // An unbalanced transfer, with the output commitments the prover wants.
    for (tag, delta) in [("plus-1", 1i128), ("minus-1", -1), ("plus-2-to-100", 1 << 100)] {
        let bad = with(&|b| b.outputs[outputs - 1].value = (b.outputs[outputs - 1].value as i128 + delta) as u128);
        emit_railgun(&format!("{prefix}/balance-{tag}"), &bad, &bad.public());
    }
    // An input value the note does not hold, with outputs that balance it.
    let bad = with(&|b| {
        let held = u128::from_be_bytes(b.inputs[0].value[16..].try_into().unwrap());
        b.inputs[0].value = word_of(held + 5);
        b.outputs[0].value += 5;
    });
    emit_railgun(&format!("{prefix}/balance-other-input-value-own-signals"), &bad, &bad.public());
    // An output out of range, and an input word of 2^128 or more.
    let bad = with(&|b| b.outputs[0].value += 1 << railgun::VALUE_BITS);
    emit_railgun(&format!("{prefix}/range-output-above-120-bits"), &bad, &bad.public());
    let bad = with(&|b| b.inputs[0].value[15] = 1);
    emit_railgun(&format!("{prefix}/range-input-above-128-bits"), &bad, &bad.public());
    // The spending key, and the token.
    emit_railgun(&format!("{prefix}/key-other-spending-key"), &with(&|b| b.spending_key[9] ^= 1), &honest);
    emit_railgun(&format!("{prefix}/key-other-token"), &with(&|b| b.token[31] ^= 1), &honest);
    // The public signals.
    emit_railgun(&format!("{prefix}/signal-bound-params-hash"), t, &claim(&|c| c.bound_params_hash[0] ^= 1));
    emit_railgun(&format!("{prefix}/signal-output-commitment"), t, &claim(&|c| c.commitments_out[1][0] ^= 1));
    emit_railgun(&format!("{prefix}/signal-outputs-swapped"), t, &claim(&|c| c.commitments_out.swap(0, 1)));
    emit_railgun(&format!("{prefix}/signal-merkle-root"), t, &claim(&|c| c.merkle_root[31] ^= 1));
}

fn main() {
    let mode = std::env::args().nth(1).unwrap_or_default();
    match mode.as_str() {
        "railgun" => {
            // The honest cases of the unit tests with two outputs, and their bad cases: a real tree of depth 4.
            for (inputs, outputs) in [(1, 2), (2, 2)] {
                let t = railgun_fixture(inputs, outputs, 4);
                emit_railgun(&format!("{inputs}x{outputs}-d4/honest"), &t, &t.public());
                railgun_bad_cases(&format!("{inputs}x{outputs}-d4"), &t);
            }
            // The transfer of `pool_proofs reject 1`: two inputs and two outputs, depth 2. That program draws
            // the Tornado Cash sample first from the same generator.
            let mut rng = Rng::new(1 + 0x7777);
            let _ = quotient::pools::tornado::sample(2, || rng.next_u64());
            let t = railgun::with_tree(railgun::sample(2, 2, 2, || rng.next_u64()), [0x5a; 32]);
            emit_railgun("2x2-d2/honest", &t, &t.public());
            railgun_bad_cases("2x2-d2", &t);
        }
        "railgun-full" => {
            // The measured cases of `pool_proofs railgun <inputs> <outputs> 16 <fixture>`: the same generator and
            // seeds.
            for (inputs, outputs) in [(2, 2), (1, 2)] {
                for number in 1..=3u64 {
                    let mut rng = Rng::new(number + 0x7777);
                    let t = railgun::with_tree(railgun::sample(inputs, outputs, 16, || rng.next_u64()), [0x5a; 32]);
                    emit_railgun(&format!("{inputs}x{outputs}-d16/fixture-{number}"), &t, &t.public());
                }
                let mut rng = Rng::new(1 + 0x7777);
                let t = railgun::with_tree(railgun::sample(inputs, outputs, 16, || rng.next_u64()), [0x5a; 32]);
                let honest = t.public();
                let mut bad = t.clone();
                bad.inputs[inputs - 1].path_elements[11][2] ^= 4;
                emit_railgun(&format!("{inputs}x{outputs}-d16/path-sibling"), &bad, &honest);
                let mut claimed = honest.clone();
                claimed.nullifiers[0] = railgun::nullifier(&t.nullifying_key, t.inputs[0].leaf_index ^ 0x8000);
                emit_railgun(&format!("{inputs}x{outputs}-d16/nullifier-claimed"), &t, &claimed);
                let mut bad = t.clone();
                bad.outputs[1].value += 1;
                emit_railgun(&format!("{inputs}x{outputs}-d16/balance-plus-1"), &bad, &bad.public());
                let mut bad = t.clone();
                bad.outputs[0].value += 1 << railgun::VALUE_BITS;
                emit_railgun(&format!("{inputs}x{outputs}-d16/range-output-above-120-bits"), &bad, &bad.public());
                let mut bad = t.clone();
                bad.spending_key[0] ^= 1;
                emit_railgun(&format!("{inputs}x{outputs}-d16/key-other-spending-key"), &bad, &honest);
            }
        }
        "privacy-pools" => {
            // The honest cases of `honest_withdrawals_reach_the_contract_statement`: lean trees of several sizes.
            for (state_leaves, state_at, asp_leaves, asp_at) in
                [(1, 0, 1, 0), (2, 1, 3, 2), (5, 4, 7, 3), (11, 10, 2, 0), (20, 7, 32, 31), (32, 0, 17, 16)]
            {
                let w = fixture(5, state_leaves, state_at, asp_leaves, asp_at);
                emit(&format!("d5/honest-{state_leaves}-{state_at}-{asp_leaves}-{asp_at}"), &w, &w.public());
            }
            let mut w = fixture(5, 5, 4, 7, 3);
            w.withdrawn_value = w.existing_value;
            emit("d5/honest-everything-withdrawn", &w, &w.public());
            w.withdrawn_value = 0;
            emit("d5/honest-nothing-withdrawn", &w, &w.public());
            // The bad cases of the unit tests, on their fixture.
            bad_cases("d5", 5, &fixture(5, 11, 6, 9, 2));
            // The cases of `pool_proofs reject 1`: both trees of depth 2, made-up siblings.
            let mut rng = Rng::new(1 + 0x7777);
            let w = sample(2, 2, || rng.next_u64());
            emit("d2/honest", &w, &w.public());
            bad_cases("d2", 2, &w);
        }
        "privacy-pools-full" => {
            // The measured cases of `pool_proofs privacy-pools 32 32 <fixture>`: the same generator and seeds.
            for number in 1..=3u64 {
                let mut rng = Rng::new(number + 0x7777);
                let w = sample(32, 32, || rng.next_u64());
                emit(&format!("d32/fixture-{number}"), &w, &w.public());
            }
            let mut rng = Rng::new(1 + 0x7777);
            let w = sample(32, 32, || rng.next_u64());
            let honest = w.public();
            let mut bad = w.clone();
            bad.state.siblings[17][3] ^= 0x40;
            emit("d32/path-state-sibling", &bad, &honest);
            let mut bad = w.clone();
            bad.asp.index ^= 1 << 30;
            emit("d32/path-asp-side", &bad, &honest);
            let mut claimed = honest.clone();
            claimed.existing_nullifier_hash[9] ^= 1;
            emit("d32/nullifier-claimed-hash", &w, &claimed);
            let mut bad = w.clone();
            bad.new_nullifier = bad.existing_nullifier;
            emit("d32/nullifier-reused", &bad, &bad.public());
            let mut bad = w.clone();
            bad.withdrawn_value = bad.existing_value + 1;
            emit("d32/amount-more-than-held-own-signals", &bad, &bad.public());
            let mut bad = w.clone();
            bad.state.declared_depth = 33;
            emit("d32/depth-declared-33", &bad, &bad.public());
        }
        _ => panic!("pool_fixtures privacy-pools | privacy-pools-full | railgun | railgun-full"),
    }
}
