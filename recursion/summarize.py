#!/usr/bin/env python3
"""Turn the raw logs of this folder into results.json.

    python3 -B summarize.py [logs directory] > results.json

Reads the logs that measure.sh and reproduce.sh write (default ./logs) and, for the comparison with the dedicated
circuits, ../circuits/results.json. Uses only the standard library.

A run is "clean" when the system's swap-out counter did not move while it ran. Medians are taken over clean runs
only. Where a case has no clean run, its runs are listed and the medians over all of them are given under a name
that says so: they show that the proofs complete and verify, and are not a fair measure of speed.
"""
import glob
import json
import os
import re
import statistics
import sys

here = os.path.dirname(os.path.abspath(__file__))
logs = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(here, "logs")

STATEMENTS = {
    "privacy-pools-32-32": {
        "what": "Privacy Pools withdrawal, state depth 32 and association-set depth 32",
        "dedicated": "privacy-pools:32:32",
        "program": "src/leanvm/programs/privacy_pools_32_32.py",
        "permutations_of_the_statement": 71,
        "check": ("check-privacy-pools-full.txt", "d32/fixture-1"),
    },
    "railgun-2x2-16": {
        "what": "RAILGUN transfer, 2 inputs x 2 outputs, depth 16",
        "dedicated": "railgun:2:2:16",
        "program": "src/leanvm/programs/railgun_2_2_16.py",
        "permutations_of_the_statement": 44,
        "check": ("check-railgun-full.txt", "2x2-d16/fixture-1"),
    },
    "railgun-1x2-16": {
        "what": "RAILGUN transfer, 1 input x 2 outputs, depth 16",
        "dedicated": "railgun:1:2:16",
        "program": "src/leanvm/programs/railgun_1_2_16.py",
        "permutations_of_the_statement": 25,
        "check": ("check-railgun-full.txt", "1x2-d16/fixture-1"),
    },
}
TABLES = ["XOR", "MUL", "SET", "DEREF", "JUMP", "SHA3"]
# The first runs were labelled before the names above were settled.
EARLIER_LABELS = {
    "privacy-pools:32:32:fixture1": "privacy-pools-32-32:fixture1:full",
    "stage1-real_end_to_end-128": "leanpcs:real_end_to_end:128:default-allocator",
    "stage1-real_end_to_end-128-decay0": "leanpcs:real_end_to_end:128",
}


def fields(line):
    return dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)


def number(text):
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def megabytes(text):
    return float(text.rstrip("M")) if text.endswith("M") else None


def value(text):
    """A field of a RESULT line: a number, a list of numbers, or the text."""
    if "," in text and all(re.fullmatch(r"-?\d+(\.\d+)?", part) for part in text.split(",")):
        return [number(part) for part in text.split(",")]
    return number(text)


def read_runs(path):
    """The measured runs of one log: each from its START line to its END line."""
    runs, page, threads, current = [], None, None, None
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("HOST "):
            host = fields(line)
            page, threads = int(host["page_bytes"]), int(host["threads"])
            date = host["date"]
        elif line.startswith("START "):
            label = fields(line)["label"]
            current = {"log": os.path.relpath(path, logs), "label": EARLIER_LABELS.get(label, label), "start": fields(line), "lines": []}
        elif current is None:
            continue
        elif line.startswith("WATCHDOG "):
            current["stopped_by_the_disk_guard"] = True
        elif line.startswith("DISK "):
            current["disk"] = fields(line)
        elif line.startswith("TIME "):
            current["time"] = fields(line)
        elif line.startswith("FAILED "):
            current["failed"] = fields(line)
        elif line.startswith("END "):
            end, start = fields(line), current.pop("start")
            (in0, out0), (in1, out1) = (map(int, x["swap_pages"].split(",")) for x in (start, end))
            time = current.pop("time", {})
            run = {
                "log": current["log"],
                "label": current["label"],
                "date": date,
                "threads": threads,
                "completed": "failed" not in current,
                "stopped_by_the_disk_guard": current.get("stopped_by_the_disk_guard", False),
                "swap_out_mb": round((out1 - out0) * page / 1e6, 1),
                "swap_in_mb": round((in1 - in0) * page / 1e6, 1),
                "clean": out1 == out0,
                "swap_in_use_before_mb": megabytes(start.get("swap_used", "")),
                "swap_in_use_after_mb": megabytes(end.get("swap_used", "")),
                "load_1min_before": number(start.get("load_1min", "")),
                "disk_free_before_mb": round(int(start["disk_free_kb"]) / 1024),
                "disk_free_lowest_mb": round(int(current.get("disk", {}).get("lowest_free_kb", start["disk_free_kb"])) / 1024),
                "disk_free_after_mb": round(int(end["disk_free_kb"]) / 1024),
                "process_wall_s": number(time.get("real_s", "")),
                "peak_resident_bytes": number(time.get("max_rss", "")),
                "peak_footprint_bytes": number(time.get("peak_footprint", "")),
            }
            for text in current["lines"]:
                if text.startswith("RESULT "):
                    run["result"] = {k: value(v) for k, v in fields(text).items()}
                elif text.startswith("NATIVE "):
                    run["native"] = {k: value(v) for k, v in fields(text).items()}
                elif text.startswith("BENCH "):
                    run["bench_line"] = {k: value(v) for k, v in fields(text).items()}
            run["text"] = current["lines"]
            runs.append(run)
            current = None
        else:
            current["lines"].append(line)
    return runs


def leanpcs_test(run):
    """What leanPCS's own `real_end_to_end` test printed."""
    out, text = {}, "\n".join(run.pop("text"))
    patterns = {
        "circuit_compiled_checked_s": r"compiled, adapted, checked in ([\d.]+) s",
        "setup_commitment_s": r"setup committed in ([\d.]+) s",
        "second_proof_s": r"prove ([\d.]+) s, open",
        "second_proof_openings_s": r"open ([\d.]+) s;",
        "peak_resident_gb_as_the_test_prints_it": r"open [\d.]+ s; peak RSS ([\d.]+) GB",
        "calldata_bytes": r"the real calldata: (\d+) B",
        "execution_gas": r"execution (\d+) \(the verifying build\)",
        "frame_bytes": r"frame of PCS claims \((\d+) B",
        "claims": r"B, (\d+) claims\) and pcs_gas",
        "draft_model_gas": r"floor \d+: (\d+)\nend to end",
        "calldata_bytes_flipped_and_rejected": r"every one of (\d+) calldata bytes flipped",
    }
    for key, pattern in patterns.items():
        found = re.search(pattern, text)
        if found:
            out[key] = number(found.group(1))
    found = re.search(r"pi2 openings W, setup, Q \(identity, pushes\): \[([\d, ]+)\] bytes", text)
    if found:
        out["second_proof_opening_bytes"] = [int(x) for x in found.group(1).split(",")]
    for key in ("pi2 stream keccak", "pi2 openings keccak"):
        found = re.search(key + r" ([0-9a-f]{8})", text)
        if found:
            out[key.replace(" ", "_") + "_first_bytes"] = found.group(1)
    out["test_passed"] = "test real_end_to_end ... ok" in text
    return out


def median(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return statistics.median(values) if values else None


def summary_of(runs, keys):
    return {"runs": len(runs), **{key: median([r["result"].get(key) for r in runs]) for key in keys}}


def check_file(name):
    path = os.path.join(logs, name)
    if not os.path.exists(path):
        return None, {}
    lines = open(path).read().splitlines()
    summary = {k: int(v) for k, v in fields(lines[-1]).items()} if lines and lines[-1].startswith("SUMMARY") else {}
    cases = {}
    for line in lines:
        if line.startswith("CASE "):
            parts = line.split()
            cases[parts[1]] = {"verdicts": fields(" ".join(["x"] + [p.split("(")[0] for p in parts[2:5]])), "line": line}
    return {"log": name, **summary}, cases


def main():
    runs = []
    for path in sorted(glob.glob(os.path.join(logs, "*.txt"))):
        if not os.path.basename(path).startswith("check-") and not path.endswith(".samples.txt"):
            runs += read_runs(path)

    out = {
        "sources": {
            "leanPCS": "leanEthereum/leanPCS 053995903ac65b735b85cfc891de23bec009efa4, unchanged, with one test file added (src/leanpcs/pool_recursion.rs)",
            "leanVM": "leanEthereum/leanVM 9d50c92a34aabb4df6b0c4502f056e1f07b26bab, patched by leanPCS's own trace writer (dump_keccak/apply.sh), with one program added (src/leanvm/pool-trace)",
            "dedicated_circuits": "../circuits (results.json), for the comparison and for the test cases' verdicts",
        },
        "host": {
            "noted_by_hand": "Apple M1 Pro, 10 cores (8 performance), 16 GB, macOS (Darwin 25.6.0), Rust 1.99.1, release mode, RUSTFLAGS=-C target-cpu=native, December 14, 2026. Between 12 and 17 GB of swap was in use throughout, and the disk had between 2 and 7 GB free.",
            "from_the_logs": sorted({(r["log"], r["threads"], r["date"]) for r in runs}),
        },
        "notes": [
            "A run is clean when the system's swap-out counter did not move while it ran.",
            "Every run that makes the second proof swapped out. Its times show that the proofs complete and verify. They are not a fair measure of speed.",
            "Unless a run's label says default-allocator, the provers ran with _RJEM_MALLOC_CONF=dirty_decay_ms:0,muzzy_decay_ms:0: freed memory goes back to the system at once. leanPCS's own setting keeps it.",
            "Gas is the contract's execution gas in leanPCS's modified EVM. draft_model_gas is leanPCS's draft pricing formula applied to that call, not a measurement.",
            "Neither route's proofs are zero knowledge. Nothing here shows that anything is secure or post-quantum.",
        ],
    }
    out["host"]["from_the_logs"] = [dict(zip(("log", "threads", "date"), x)) for x in out["host"]["from_the_logs"]]

    # leanPCS's own end-to-end test on its committed first proof of 128 signatures.
    own = [r for r in runs if r["label"].startswith("leanpcs:real_end_to_end")]
    out["leanpcs_own_test_128_signatures"] = [{**{k: v for k, v in r.items() if k != "text"}, **leanpcs_test(r)} for r in own]

    # leanPCS's own test of its contract's gas at its two shapes.
    out["leanpcs_own_gas_test"] = []
    for r in runs:
        if r["label"] == "leanpcs:real_gas":
            text = "\n".join(r["text"])
            for name, pairs, code, gas in re.findall(
                r"(keccak\w+) × D16v: 2\^24 positions, (\d+) pairs.*?code (\d+) B.*?execution: (\d+);", text, re.S
            ):
                out["leanpcs_own_gas_test"].append({
                    "log": r["log"],
                    "first_proof": {"keccak128_rec4": "128 signatures", "keccak_rec4": "400 signatures"}.get(name, name),
                    "log_positions": 24,
                    "selector_pairs": int(pairs),
                    "contract_code_bytes": int(code),
                    "execution_gas_on_sample_calldata": int(gas),
                })

    # The programs against the dedicated circuits' verdicts.
    out["program_checks"], cases = [], {}
    for name in ("check-privacy-pools-small.txt", "check-privacy-pools-full.txt", "check-railgun-small.txt", "check-railgun-full.txt"):
        summary, found = check_file(name)
        if summary:
            out["program_checks"].append(summary)
            cases[name] = found

    advice = os.path.join(logs, "check-bad-advice.txt")
    if os.path.exists(advice):
        out["bad_advice_checks"] = [
            {"log": "check-bad-advice.txt", "case": f["case"], "tried": int(f["bad_advice_tried"]), "refused": int(f["refused"])}
            for f in (fields(line) for line in open(advice) if line.startswith("SUMMARY "))
        ]

    mutation = os.path.join(logs, "mutation.txt")
    if os.path.exists(mutation):
        out["checks_removed_one_at_a_time"] = []
        for line in open(mutation):
            found = re.match(r'MUTATION check="([^"]*)" programs_changed=(\d+) disagreements_with_the_circuit=(\d+) bad_advice_accepted=(\d+) noticed=(\w+)(?: note="([^"]*)")?', line)
            if found:
                out["checks_removed_one_at_a_time"].append({
                    "check_removed": found.group(1),
                    "noticed": found.group(5) == "yes",
                    "cases_where_the_program_then_disagrees_with_the_circuit": int(found.group(3)),
                    "bad_advice_then_accepted": int(found.group(4)),
                    **({"why_not_noticed": found.group(6)} if found.group(6) else {}),
                })

    dedicated_path = os.path.join(here, "..", "circuits", "results.json")
    dedicated = json.load(open(dedicated_path))["cases"] if os.path.exists(dedicated_path) else {}

    out["statements"] = {}
    for name, about in STATEMENTS.items():
        mine = [r for r in runs if r["label"].startswith(name + ":") and "result" in r]
        light = [r for r in mine if r["result"]["mode"] != "full"]
        full_all = [r for r in runs if r["label"].startswith(name + ":") and r["label"].endswith(":full")]
        full = [r for r in full_all if "result" in r]
        entry = {"what": about["what"]}
        # The program.
        line = cases.get(about["check"][0], {}).get(about["check"][1], {}).get("line", "")
        found = re.search(r"rows=(\S+) cycles=(\d+) memory_cells=(\d+)", line)
        if found:
            rows = dict(pair.split("=") for pair in found.group(1).split(","))
            hashes = int(rows["SHA3"])
            entry["program"] = {
                "file": about["program"],
                "instructions_by_table": {k: int(v) for k, v in rows.items()},
                "instructions": int(found.group(2)),
                "memory_cells": int(found.group(3)),
                "permutations_of_the_statement": about["permutations_of_the_statement"],
                "permutations_added_to_reach_65_hash_rows": hashes - about["permutations_of_the_statement"],
            }
        # The first proof, and the second proof's circuit: every run gives them; the light ones did not swap.
        every = [r for r in mine if r["completed"]]
        if every:
            sample = every[0]["result"]
            clean = [r for r in every if r["clean"] and r["result"]["mode"] != "full"]
            entry["first_proof"] = {
                "table_heights": sample["heights"],
                "log_memory": sample["log_memory"],
                "log_bytecode": sample["log_bytecode"],
                "stream_bytes": sample["pi1_stream_bytes"],
                "opening_proof_bytes": sample["pi1_opening_bytes"],
                "claims_variables": sample["pi1_claim_vars"],
                "runs_without_swap_out_in_light_modes": len(clean),
                "median_over_those_runs": summary_of(clean, ["pi1_stream_s", "pi1_total_s", "pi1_verify_ms"]) if clean else None,
            }
        with_circuit = [r for r in every if "pi2_positions_used" in r["result"]]
        if with_circuit:
            sample = with_circuit[0]["result"]
            entry["second_proof_circuit"] = {
                "log_positions": sample["pi2_log_positions"],
                "positions_used": sample["pi2_positions_used"],
                "fill": round(sample["pi2_positions_used"] / 2 ** sample["pi2_log_positions"], 4),
                "selector_pairs": sample["pi2_selector_pairs"],
                "keccak_256_calls_of_the_first_proofs_verifier": sample["pi2_keccak_calls"],
                "keccak_f_permutations_in_the_circuit": sample["pi2_permutations"],
                "contract_code_bytes": sample["contract_code_bytes"],
                "execution_gas_on_sample_calldata": sample["sample_execution_gas"],
                "checked_on_the_first_proof_in": sorted({r["log"] for r in with_circuit}),
            }
        # The whole route.
        keys = ["pi1_total_s", "pi2_setup_s", "pi2_prove_s", "pi2_open_s", "pi2_verify_us", "pi2_verify_openings_ms"]
        entry["whole_route"] = {
            "runs_total": len(full_all),
            "runs_completed": len(full),
            "runs_without_swap_out": len([r for r in full if r["clean"]]),
            "median_over_clean_runs": None,
            "median_over_all_runs_including_swapped": None,
            "runs": [],
        }
        for r in full_all:
            record = {k: v for k, v in r.items() if k not in ("text", "result")}
            if "result" in r:
                res = r["result"]
                record.update({k: res[k] for k in keys if k in res})
                # Earlier logs give the two verification times in seconds.
                if "pi2_verify_s" in res:
                    record["pi2_verify_us"] = "below 50 (the log gives 0.0000 s)" if res["pi2_verify_s"] == 0 else round(1e6 * res["pi2_verify_s"])
                if "pi2_verify_openings_s" in res:
                    record["pi2_verify_openings_ms"] = round(1e3 * res["pi2_verify_openings_s"], 2)
                record["prove_s"] = round(res["pi1_total_s"] + res["pi2_prove_s"] + res["pi2_open_s"], 3)
            entry["whole_route"]["runs"].append(record)
        done = [r for r in entry["whole_route"]["runs"] if "prove_s" in r]

        def over(group):
            return {
                "runs": len(group),
                **{k: median([r.get(k) for r in group]) for k in ["pi1_total_s", "pi2_prove_s", "pi2_open_s", "prove_s", "pi2_setup_s"]},
                "peak_resident_bytes": median([r["peak_resident_bytes"] for r in group]),
                "peak_footprint_bytes": median([r["peak_footprint_bytes"] for r in group]),
            }

        if [r for r in done if r["clean"]]:
            entry["whole_route"]["median_over_clean_runs"] = over([r for r in done if r["clean"]])
        if done:
            entry["whole_route"]["median_over_all_runs_including_swapped"] = over(done)
            res = full[0]["result"]
            entry["contract_check"] = {
                "calldata_bytes": res["calldata"],
                "calldata_zero_bytes": sorted({r["result"]["calldata_zero_bytes"] for r in full}),
                "claims": res["claims"],
                "claims_frame_bytes": res["frame_bytes"],
                "execution_gas": res["execution"],
                "draft_model_gas": res["draft_model_gas"],
                "first_proof_opening_proof_bytes": res["pi1_opening_bytes"],
                "second_proof_opening_proof_bytes": res["pi2_opening_bytes"],
                "proof_data_bytes": sum(res["pi1_opening_bytes"]) + sum(res["pi2_opening_bytes"]),
            }
        if about["dedicated"] in dedicated:
            d = dedicated[about["dedicated"]]
            entry["dedicated_circuit_for_comparison"] = {
                "from": "../circuits/results.json, cases." + about["dedicated"],
                **{k: d[k] for k in ("keccak_permutations", "rows", "log_table_rows", "outside_prototype_parameters", "runs_total", "runs_without_swap_out", "median_over_clean_runs", "median_over_all_runs_including_swapped", "contract_check")},
            }
        out["statements"][name] = entry

    # The hash chains: how the cost moves with the amount of hashing alone.
    out["synthetic_hash_chains"] = []
    for r in sorted((r for r in runs if r["label"].startswith("synthetic:") and "result" in r), key=lambda r: int(r["label"].split(":")[1])):
        res = r["result"]
        out["synthetic_hash_chains"].append({
            "hash_instructions": int(r["label"].split(":")[1]),
            "log": r["log"],
            "clean": r["clean"],
            "instructions_by_table": dict(zip(TABLES, res["rows"])),
            "table_heights": res["heights"],
            "log_memory": res["log_memory"],
            "first_proof_to_its_stream_s": res["pi1_stream_s"],
            "first_proof_with_openings_s": res["pi1_total_s"],
            "first_proof_stream_bytes": res["pi1_stream_bytes"],
            "first_proof_opening_proof_bytes": res["pi1_opening_bytes"],
            "peak_resident_bytes_after_first_proof": res["peak_rss_after_pi1"],
            "second_proof_log_positions": res.get("pi2_log_positions"),
            "second_proof_positions_used": res.get("pi2_positions_used"),
            "selector_pairs": res.get("pi2_selector_pairs"),
            "keccak_f_permutations_in_the_circuit": res.get("pi2_permutations"),
            "execution_gas_on_sample_calldata": res.get("sample_execution_gas"),
            "contract_code_bytes": res.get("contract_code_bytes"),
        })

    # leanVM's own prover on the same programs: another proof system, which no contract here verifies.
    out["leanvm_own_prover"] = [
        {"log": r["log"], "clean": r["clean"], "peak_footprint_bytes": r["peak_footprint_bytes"], **r["native"]}
        for r in runs if "native" in r
    ]

    # Every measured run, as the logs give it.
    out["runs"] = [{k: v for k, v in r.items() if k != "text"} for r in runs]
    json.dump(out, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
