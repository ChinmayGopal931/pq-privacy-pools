"""Recompute the signature-in-the-transaction estimates at two leanSPHINCS sizes (Python 3.10+).

EIP-8141 at 43e55e93 lists a 36-byte key and a 5,646-byte signature. ethereum/lean-sphincs at
b8baf1bf (2026-12-14) lists a 40-byte key and a 6,772-byte signature. The recorded results use
the first; this prints both from the same inputs.
"""
import json
import statistics
from pathlib import Path

import model

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"eip_8141_43e55e93": 36 + 5646, "lean_sphincs_b8baf1bf": 40 + 6772}
LEANPCS_CHECK = 16013


def inline(tail, slots, app_bytes, zeros, common, groth16=None):
    model.RATES["leanSPHINCS"] = (tail, 32, 22_000)
    return model.gas_case("leanSPHINCS", groth16 is None, slots, app_bytes, zeros,
                          LEANPCS_CHECK if groth16 is None else groth16, common=common)


def by_proof_system(tail, transactions):
    """Tornado Cash with the signature in the transaction, Groth16 against leanPCS, by kind."""
    kinds = {}
    for t in transactions:
        if t["protocol"] != "tornado":
            continue
        i = t["frame_estimates"]["inputs"]
        args = (tail, i["new_slots"], i["calldata_bytes"], i["zero_bytes"], i["everything_else"])
        kinds.setdefault(t["kind"], []).append(
            (inline(*args, groth16=i["verifier_gas"])["total"], inline(*args)["total"]))
    return {kind: {"groth16": statistics.median(g for g, _ in rows),
                   "leanpcs": statistics.median(p for _, p in rows),
                   "leanpcs_minus_groth16": statistics.median(p for _, p in rows)
                   - statistics.median(g for g, _ in rows)}
            for kind, rows in kinds.items()}


def main():
    mainnet = json.loads((ROOT / "mainnet" / "results.json").read_text())
    contracts = json.loads((ROOT / "contracts" / "results.json").read_text())
    tornado = [t["frame_estimates"]["inputs"] for t in mainnet["transactions"]
               if (t["protocol"], t["kind"]) == ("tornado", "relayer, via router")]
    steady = [f for f in contracts["frame_estimates"] if f["scenario"] == "steady"]
    out = {}
    for name, tail in SIZES.items():
        rows = {"tornado withdrawal, relayer via router": statistics.median(
            inline(tail, i["new_slots"], i["calldata_bytes"], i["zero_bytes"], i["everything_else"])["total"]
            for i in tornado)}
        for f in steady:
            i = f["inputs"]
            total = inline(tail, 0, i["wallet_app_bytes"], i["wallet_zero_bytes"],
                           i["wallet_execution"])["total"] + i["wallet_state"]
            rows[f"{f['protocol']} {f['operation']}"] = {
                "signature_in_transaction": total,
                "aggregated": f["wallet_aggregated"]["total"],
                "difference": total - f["wallet_aggregated"]["total"]}
        out[name] = {"key_and_signature_bytes": tail, "estimates": rows,
                     "tornado_by_proof_system": by_proof_system(tail, mainnet["transactions"])}
    recorded = {f"{f['protocol']} {f['operation']}": f["wallet_inline"]["total"] for f in steady}
    first = out["eip_8141_43e55e93"]["estimates"]
    assert all(first[k]["signature_in_transaction"] == v for k, v in recorded.items())
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
