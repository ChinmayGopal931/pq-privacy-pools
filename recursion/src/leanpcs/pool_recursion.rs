// Research code for pq-privacy-pools/recursion. A test for leanEthereum/leanPCS at 0539959 (MIT OR Apache-2.0),
// to be copied to crates/leanvm/rec/tests/. It changes nothing in leanPCS: it calls the functions that leanPCS's
// own tests call (tests/pipeline.rs, tests/pi2_real.rs, crates/leanvm/univariate/tests/prove_real.rs), in the same
// order, on a trace of another program. Synthetic inputs only. Not audited.
//! The recursion route on one Keccak VM trace, step by step, each step checked before the next:
//!
//! 1. the trace's shape, and the setup commitment `F` of its program;
//! 2. the first proof (π1-rec4) and its three opening proofs; leanPCS's Rust verifier on it; flipped bytes refused;
//! 3. with `POOL_MODE=circuit` or `full`: the circuit of the second proof (π2), compiled from the first proof's
//!    recorded verifier, filled with the first proof and checked row by row; the gas of its verifier contract on
//!    sample calldata, measured as leanPCS's `real_gas` test measures it (no second proof is needed for that);
//! 4. with `POOL_MODE=full`: the second proof and its four opening proofs; the Rust verifier on it; the contract
//!    on the real calldata with a frame that declares the seven claims; flipped calldata bytes refused; the gas.
//!
//! `LEANVM_TRACE=<trace dir> POOL_MODE=pi1|circuit|full cargo test --release -p leanvm_rec --test pool_recursion \
//!  -- --ignored --nocapture`. `POOL_PUBLIC=<64 hex digits>` also checks the trace's public input.
//!
//! It prints one `RESULT` line at the end, after every check of the mode has passed.

#[global_allocator]
static ALLOC: bench::Jemalloc = bench::Jemalloc;

use std::time::Instant;

use leanvm_rec::circuit::compile::{Inputs, pi2};
use leanvm_rec::pi2::adapt;
use leanvm_rec::pi2::contract::{self, Instance, calldata, record_verifier, sample_stream};
use leanvm_rec::pi2::prover::{self, Setup, claims_hold, open, prove as prove2, public_scalars, verify_openings};
use leanvm_rec::pi2::verifier::Spec;
use leanvm_statement::shapes::PROGRAM_IV;
use leanvm_statement::transcript::Checks;
use leanvm_univariate::claims::Commitment;
use leanvm_univariate::contract::record_verifier_with;
use leanvm_univariate::prover::prove::{Config, OpeningProof, Proof, prove_streaming, verify};
use leanvm_univariate::prover::trace::Trace;
use pcs_claim::PcsClaim;
use primitives::field::F192;

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}

fn peak_gb() -> f64 {
    bench::peak_rss_bytes() as f64 / 1e9
}

/// An opening proof's size as leanPCS counts it: 24 bytes a field element, 8 a word of an opened row, 32 a sibling.
fn opening_bytes(p: &fiat_shamir::transcript::Proof) -> usize {
    24 * p.stream.len()
        + (p.merkle.iter())
            .map(|m| m.leaf_data.iter().map(|r| 8 * r.len()).sum::<usize>() + 32 * m.sibling_hashes.len())
            .sum::<usize>()
}

fn with_stream(proof: &Proof, stream: Vec<u8>) -> Proof {
    Proof {
        stream,
        openings: proof
            .openings
            .iter()
            .map(|o| OpeningProof {
                commitment: o.commitment,
                root: o.root,
                ood: o.ood,
                vars: o.vars,
                point: o.point.clone(),
                value: o.value,
                proof: o.proof.clone(),
            })
            .collect(),
    }
}

#[test]
#[ignore]
fn pool_recursion() {
    let Some(dir) = std::env::var_os("LEANVM_TRACE") else {
        println!("LEANVM_TRACE is not set: nothing to prove");
        return;
    };
    let mode = std::env::var("POOL_MODE").unwrap_or_else(|_| "pi1".into());
    assert!(["pi1", "circuit", "full"].contains(&mode.as_str()), "POOL_MODE is pi1, circuit or full");
    // The recorder and the compiler recurse deeply: a thread with a large stack, as leanPCS's tests use.
    let run = move || {
        parallel::init();
        let mut result: Vec<(String, String)> = vec![("mode".into(), mode.clone())];
        let mut put = |key: &str, value: String| result.push((key.to_string(), value));

        // 1. The trace, its shape, the setup commitment of its program.
        let started = Instant::now();
        let mut trace = Trace::load(std::path::Path::new(&dir)).expect("a trace");
        trace.place();
        let shape = trace.shape();
        shape.validate().expect("a shape the verifier can be built for");
        let roots = leanvm_univariate::prover::setup::shape_roots(
            &shape,
            &leanvm_univariate::prover::columns::setup_polys(&trace),
        );
        let public = trace.public_input();
        if let Ok(want) = std::env::var("POOL_PUBLIC") {
            // The trace's public input is the 32-byte value with each lane of eight bytes reversed.
            let lanes: Vec<u8> = public.chunks(8).flat_map(|lane| lane.iter().rev().copied()).collect();
            assert_eq!(hex(&lanes), want.to_lowercase(), "the trace's public input");
        }
        println!(
            "trace {}: rows {:?}, heights {:?}, memory 2^{}, bytecode 2^{}; setup commitment F {} ({:.2} s)",
            std::path::Path::new(&dir).display(),
            trace.rows,
            trace.heights,
            trace.log_memory,
            trace.log_bytecode,
            hex(&roots.f),
            started.elapsed().as_secs_f64()
        );
        put("rows", trace.rows.iter().map(|r| r.to_string()).collect::<Vec<_>>().join(","));
        put("heights", trace.heights.iter().map(|r| r.to_string()).collect::<Vec<_>>().join(","));
        put("log_memory", trace.log_memory.to_string());
        put("log_bytecode", trace.log_bytecode.to_string());
        put("public_input", hex(&public));

        // 2. The first proof, as tests/pipeline.rs makes it, and its verification, as tests/prove_real.rs does it.
        let variant = leanvm_rec::PI1;
        let config = Config {
            variant,
            low_memory: false,
            check: false,
            garbage: false,
            roots,
        };
        let started = Instant::now();
        let mut streamed = 0.0;
        let (proof, report) = prove_streaming(&trace, trace.keccak_flock(), &PROGRAM_IV, config, |_| {
            streamed = started.elapsed().as_secs_f64()
        })
        .expect("the first proof");
        let pi1_total = started.elapsed().as_secs_f64();
        for (c, placed, vars) in &report.stacks {
            println!("  first proof, table {c:?}: {placed} words placed, committed as 2^{vars} words");
        }
        let started = Instant::now();
        verify(&shape, &PROGRAM_IV, &roots, &public, &proof, variant).expect("the Rust verifier accepts the first proof");
        let pi1_verify = started.elapsed().as_secs_f64();
        // The claims the Rust verifier derives are the three the opening proofs prove.
        let order: Vec<Commitment> = proof.openings.iter().map(|o| o.commitment).collect();
        assert_eq!(order, [Commitment::C1, Commitment::C2, Commitment::Setup]);
        assert_eq!(proof.openings[2].root, roots.f, "the setup claim is on the program's commitment");
        let (reduced1, zero, nonzero) = leanvm_univariate::contract::rust_verifier_with(
            &shape,
            &PROGRAM_IV,
            &roots,
            &public,
            &proof.stream,
            variant,
        )
        .expect("the Rust verifier's reduction");
        assert!(zero.iter().all(|x| *x == Default::default()) && nonzero.iter().all(|x| *x != Default::default()));
        let recorded = record_verifier_with(&shape, variant, &roots);
        assert_eq!(recorded.stream_len, proof.stream.len());
        let pi1_claims: Vec<PcsClaim> = proof.openings.iter().map(|o| o.claim()).collect();
        let derived = leanvm_univariate::contract::expected_claims(&recorded, &reduced1, &proof.stream);
        assert_eq!(
            derived.iter().map(|c| c.encode()).collect::<Vec<_>>(),
            pi1_claims.iter().map(|c| c.encode()).collect::<Vec<_>>(),
            "the verifier's three claims are the ones the opening proofs prove"
        );
        // Flipped bytes: five places in the proof, and the public input.
        let len = proof.stream.len();
        let mut refused = 0;
        for at in [0usize, 40, len / 2, len - 30, len - 100] {
            let mut bad = proof.stream.clone();
            bad[at] ^= 1;
            refused += verify(&shape, &PROGRAM_IV, &roots, &public, &with_stream(&proof, bad), variant).is_err() as usize;
        }
        assert_eq!(refused, 5, "every flipped proof byte is refused");
        for at in [0usize, 13, 31] {
            let mut other = public;
            other[at] ^= 1;
            assert!(
                verify(&shape, &PROGRAM_IV, &roots, &other, &proof, variant).is_err(),
                "another public input is refused"
            );
        }
        println!(
            "first proof: {:.3} s to its stream, {:.3} s with its three opening proofs; stream {} B, opening proofs {:?} B; \
             verified in Rust in {:.3} s; 5 flipped proof bytes and 3 flipped public-input bytes refused; peak RSS {:.2} GB",
            streamed,
            pi1_total,
            report.stream_bytes,
            report.opening_bytes,
            pi1_verify,
            peak_gb()
        );
        put("pi1_stream_s", format!("{streamed:.3}"));
        put("pi1_total_s", format!("{pi1_total:.3}"));
        put("pi1_verify_ms", format!("{:.2}", 1e3 * pi1_verify));
        put("pi1_stream_bytes", report.stream_bytes.to_string());
        put("pi1_opening_bytes", report.opening_bytes.iter().map(|b| b.to_string()).collect::<Vec<_>>().join(","));
        put("pi1_claim_vars", pi1_claims.iter().map(|c| c.n.to_string()).collect::<Vec<_>>().join(","));
        put("peak_rss_after_pi1", bench::peak_rss_bytes().to_string());
        if mode == "pi1" {
            return result;
        }

        // 3. The second proof's circuit: the first proof's verifier, compiled, filled with the first proof, checked.
        let started = Instant::now();
        let c = pi2(
            &recorded,
            &Inputs {
                program_iv: PROGRAM_IV,
                public,
                stream: &proof.stream,
            },
        );
        let compiled_s = started.elapsed().as_secs_f64();
        assert_eq!(c.finished.circuit.check(&c.finished.witness, &c.public), Ok(()), "the circuit holds on the first proof");
        let stats = &c.finished.stats;
        println!(
            "second proof's circuit: 2^{} positions, {} used ({:.1}%), {} selector pairs; the first proof's verifier makes \
             {} Keccak-256 calls and {} Keccak-f permutations in it (the three claims' hashes included); compiled in {compiled_s:.2} s",
            stats.log_n,
            stats.positions_used,
            100.0 * stats.fill(),
            stats.pairs,
            c.keccak_calls,
            c.permutations
        );
        put("pi2_log_positions", stats.log_n.to_string());
        put("pi2_positions_used", stats.positions_used.to_string());
        put("pi2_selector_pairs", stats.pairs.to_string());
        put("pi2_keccak_calls", c.keccak_calls.to_string());
        put("pi2_permutations", c.permutations.to_string());
        let pi1_iv = c.pi1_iv;
        let circuit = adapt::adapt(&c.finished.circuit);
        let witness = adapt::witness(&c.finished.witness);
        let (public_input, values) = adapt::public_values(&c.public);
        assert_eq!(public_input, public);
        let calls = c.finished.circuit.calls.clone();
        drop(c);
        circuit
            .check(&witness, &public_scalars(&public_input, &values), F192::new(3, 5, 7))
            .expect("the adapted circuit holds");
        let spec = Spec::of(&circuit);
        // The contract's gas depends on the circuit, not on the proof: leanPCS's `real_gas` measures it on sample
        // calldata with a placeholder for the setup commitment, and checks the contract against the Rust verifier.
        {
            let inst = Instance::new(&circuit, &spec, [0x44; 32], F192::new(5, 6, 7), &pi1_iv, &calls);
            let recorded2 = record_verifier(&spec);
            let gas = contract::measure(&inst, &recorded2);
            print!("{}", gas.table("the contract on sample calldata (no second proof)"));
            let stream = sample_stream(recorded2.stream_len, 13);
            let words = contract::parity(&inst, &recorded2, &[0x5a; 32], &contract::sample_hashed(&inst), &stream);
            println!("the contract returns the Rust verifier's {words} words on a sample stream");
            put("sample_calldata_bytes", gas.calldata_bytes.to_string());
            put("sample_execution_gas", gas.execution.to_string());
            put("contract_code_bytes", gas.code_bytes.to_string());
            put("claims_declared", gas.declared.to_string());
        }
        put("peak_rss_after_circuit", bench::peak_rss_bytes().to_string());
        if mode == "circuit" {
            return result;
        }

        // 4. The second proof, its opening proofs, and the contract on the real calldata.
        let started = Instant::now();
        let setup = Setup::new(&circuit);
        let inst = Instance::new(&circuit, &spec, setup.root(), setup.ood(), &pi1_iv, &calls);
        let iv = inst.iv;
        assert_eq!(iv, prover::iv(&pi1_iv, &circuit.digest(), &setup.root(), setup.ood(), circuit.log_n));
        let setup_s = started.elapsed().as_secs_f64();
        let started = Instant::now();
        let proved = prove2(&circuit, &spec, &setup, &iv, &public_input, &values, &witness);
        let pi2_prove = started.elapsed().as_secs_f64();
        assert_eq!(claims_hold(&proved, &setup), [true; 4], "the second proof's claims hold on its tables");
        let stream = proved.stream.clone();
        let started = Instant::now();
        let (reduced, roots2, openings) = open(proved, &setup);
        let pi2_open = started.elapsed().as_secs_f64();
        let started = Instant::now();
        assert_eq!(
            verify_openings(circuit.log_n, &reduced, &roots2, &setup.root(), setup.ood(), &openings),
            Ok(()),
            "the second proof's four opening proofs verify"
        );
        let pi2_verify_openings = started.elapsed().as_secs_f64();
        let sizes: Vec<usize> = openings.proofs.iter().map(opening_bytes).collect();
        println!(
            "second proof: setup commitment {setup_s:.2} s (once a circuit), proof {pi2_prove:.3} s, four opening proofs \
             {pi2_open:.3} s; stream {} B, opening proofs {sizes:?} B; openings verified in Rust in {pi2_verify_openings:.3} s; peak RSS {:.2} GB",
            stream.len(),
            peak_gb()
        );
        // The frame: the first proof's three claims, then the second proof's four.
        let recorded2 = record_verifier(&spec);
        let pi2_claims = prover::claims(circuit.log_n, &reduced, &roots2, &setup.root(), setup.ood());
        let block: Vec<PcsClaim> = pi1_claims.iter().chain(&pi2_claims).cloned().collect();
        // The second proof's Rust verifier, every identity enforced, with the first proof's claim hashes as the frame
        // gives them.
        let words = prover::frame_words(&values);
        let hashed: Vec<Vec<u8>> =
            contract::frame_payloads(&spec).iter().map(|&p| block[p as usize].encode()).collect();
        assert_eq!(
            hashed.iter().map(|c| leanvm_statement::transcript::keccak256(c)).collect::<Vec<_>>(),
            words,
            "the circuit's public claim hashes are the Keccak-256s of the first proof's claims"
        );
        let started = Instant::now();
        let (reduced_again, _) =
            leanvm_rec::pi2::verifier::verify(&spec, &iv, &public_input, &words, &stream, Checks::Enforce)
                .expect("the Rust verifier accepts the second proof");
        let pi2_verify = started.elapsed().as_secs_f64();
        let expected = contract::expected_claims(&inst, &recorded2, &reduced_again, &stream);
        let payloads = contract::payloads(&inst);
        for (&p, claim) in payloads.iter().zip(&expected) {
            assert_eq!(block[p], *claim, "payload {p}: the verifier's claim is the one its opening proof proves");
        }
        // The contract.
        let data = calldata(&public_input, &stream);
        let (accepted, made) = contract::run(&inst, &recorded2, &data, &block);
        assert!(accepted, "the contract accepts");
        assert_eq!(made, payloads.iter().map(|&p| block[p].encode()).collect::<Vec<_>>());
        contract::parity(&inst, &recorded2, &public_input, &hashed, &stream);
        // Refused: every calldata byte before the frame's index flipped at bits 0 and 7, a claim left out, a claim of
        // the first proof changed.
        let code = contract::compile_verifier(&inst, &recorded2, false).code;
        let honest = contract::block(&block);
        let ok = |d: &[u8], f: &leanvm_statement::evm::machine::PcsFrame| {
            leanvm_statement::evm::machine::call(&code, &[], d, f).attests()
        };
        assert!(ok(&data, &honest));
        let mut flipped = 0;
        for at in 0..data.len() - 1 {
            for bit in [0, 7] {
                let mut bad = data.clone();
                bad[at] ^= 1 << bit;
                assert!(!ok(&bad, &honest), "calldata byte {at} flipped at bit {bit} is accepted");
                flipped += 1;
            }
        }
        assert!(!ok(&data, &contract::block(&block[..block.len() - 1])), "a claim left out is accepted");
        for k in 0..block.len() {
            let mut b = block.clone();
            b[k].value += F192::ONE;
            assert!(!ok(&data, &contract::block(&b)), "claim {k} changed is accepted");
        }
        let (ok_gas, execution) = contract::verifying_execution(&inst, &recorded2, &data, &block);
        assert!(ok_gas);
        let zero = data.iter().filter(|&&b| b == 0).count();
        let alone = contract::transaction_of(&data, execution, &[]);
        let with = contract::transaction_of(&data, execution, &block);
        let frame = honest.data();
        println!(
            "contract: accepts the real calldata, {} B ({zero} zero), execution {execution} gas; {flipped} flipped calldata \
             bits, a missing claim and {} changed claims refused; frame of claims {} B, {} claims; the second proof \
             verified in Rust in {:.0} microseconds",
            data.len(),
            block.len(),
            frame.len(),
            block.len(),
            1e6 * pi2_verify
        );
        println!(
            "leanPCS's draft pricing of that call, not a measurement: alone standard {} / floor {}; with the frame and \
             the claims' charge standard {} / floor {}, paid {}",
            alone.standard, alone.floor, with.standard, with.floor, with.total
        );
        put("pi2_setup_s", format!("{setup_s:.3}"));
        put("pi2_prove_s", format!("{pi2_prove:.3}"));
        put("pi2_open_s", format!("{pi2_open:.3}"));
        put("pi2_verify_us", format!("{:.0}", 1e6 * pi2_verify));
        put("pi2_verify_openings_ms", format!("{:.2}", 1e3 * pi2_verify_openings));
        put("pi2_stream_bytes", stream.len().to_string());
        put("pi2_opening_bytes", sizes.iter().map(|b| b.to_string()).collect::<Vec<_>>().join(","));
        put("calldata", data.len().to_string());
        put("calldata_zero_bytes", zero.to_string());
        put("execution", execution.to_string());
        put("frame_bytes", frame.len().to_string());
        put("claims", block.len().to_string());
        put("draft_model_alone", alone.total.to_string());
        put("draft_model_gas", with.total.to_string());
        put("calldata_keccak", hex(&primitives::hash::hash(&data)));
        put("peak_rss", bench::peak_rss_bytes().to_string());
        result
    };
    let result = std::thread::Builder::new().stack_size(1 << 30).spawn(run).expect("a thread").join().expect("no panic");
    println!(
        "RESULT {}",
        result.iter().map(|(k, v)| format!("{k}={v}")).collect::<Vec<_>>().join(" ")
    );
}
