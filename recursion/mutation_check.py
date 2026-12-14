#!/usr/bin/env python3
"""Remove one check at a time from the programs and see whether the tests notice.

    python3 -B mutation_check.py <path to pool-trace> > logs/mutation.txt

A test that passes says little unless it would fail without the check. For each entry below this script writes a
copy of src/leanvm/programs with one check removed, and reruns the two tests of src/leanvm/pool-trace on it:

- `check`: the program against the dedicated circuits' verdicts on every test case. A removed check is noticed
  when the program now disagrees with the circuit on some case.
- `hints`: bad advice on accepted cases. A removed check is noticed when some bad advice is now accepted.

A removal that neither test notices is printed as such, with the reason where I know it. It does not mean the
check is unnecessary: it means these tests do not show that it is necessary.
"""
import os
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
programs = os.path.join(here, "src", "leanvm", "programs")
fixtures = os.path.join(here, "src", "fixtures")
CASES = {
    "privacy_pools": ["privacy-pools-small.txt", "privacy-pools-full.txt"],
    "railgun": ["railgun-small.txt", "railgun-full.txt"],
}
ADVICE = {
    "privacy_pools": [("privacy-pools-full.txt", "d32/fixture-1"), ("privacy-pools-small.txt", "d5/honest-11-10-2-0")],
    "railgun": [("railgun-full.txt", "2x2-d16/fixture-1"), ("railgun-full.txt", "1x2-d16/fixture-1")],
}

# (name, which programs, the text to find, what to put in its place, a note for a removal the tests do not notice)
MUTATIONS = [
    ("privacy-pools: the declared state depth is at most the maximum", "privacy_pools",
     "    assert state_above == 0\n", "", ""),
    ("privacy-pools: the declared association-set depth is at most the maximum", "privacy_pools",
     "    assert asp_above == 0\n", "", ""),
    ("privacy-pools: the new nullifier differs from the existing one", "privacy_pools",
     "    assert differ != 0\n", "", ""),
    ("privacy-pools: a level keeps its node where the sibling is zero", "privacy_pools",
     "    present = z0 + z1 + z0 * z1\n", "    present = z0 + z1 + z0 * z1 + z0 + z1 + z0 * z1 + 1\n", ""),
    ("privacy-pools: a value is the integer its 128 bits spell", "privacy_pools",
     "    assert acc == v\n", "",
     "leanVM's interpreter computes these bits from the value itself, so the tests cannot give bits that disagree with it; a value outside 128 bits is still refused, by the hash instruction"),
    ("privacy-pools: the nonzero flag of a sibling cell is 1 when the cell is not zero", "privacy_pools",
     "    assert s * z == s\n", "", ""),
    ("privacy-pools: the nonzero flag of a sibling cell is 0 or 1", "privacy_pools",
     "    assert z * z == z\n", "",
     "redundant: the check that the flag is 1 for a nonzero cell already forces it to 0 or 1"),
    ("privacy-pools: a bit of the leaf index is 0 or 1", "privacy_pools",
     "    assert bit * bit == bit\n", "", ""),
    ("privacy-pools: the first two lanes of the context are 64 bits", "privacy_pools",
     "    assert_in_k(context[0], context[1])\n", "",
     "the bad advice still reaches another y than the public input; a test would need the y of the depth the bad lane smuggles in"),
    ("railgun: the input values and the output values have the same sum", "railgun",
     "    assert total_in == total_out\n", "", ""),
    ("railgun: the second input's path reaches the first input's root", "railgun",
     "    assert root_1_0 == root_0_0\n    assert root_1_1 == root_0_1\n", "", ""),
    ("railgun: the high half of an input value is zero", "railgun",
     "    assert value_in_0_high == 0\n", "", ""),
    ("railgun: an output value is below 2^120", "railgun",
     "    for k in unroll(0, 120):\n", "    for k in unroll(0, 128):\n",
     "the test cases give the program an output's low 120 bits, as the circuit takes them, and the bad advice with bit 120 set then fails the balance"),
]


def run(binary, arguments):
    done = subprocess.run([binary] + arguments, capture_output=True, text=True)
    return done.stdout


def main():
    binary = sys.argv[1]
    noticed = 0
    for name, family, find, put, note in MUTATIONS:
        with tempfile.TemporaryDirectory() as directory:
            changed = 0
            for file in sorted(os.listdir(programs)):
                text = open(os.path.join(programs, file)).read()
                if file.startswith(family) and find in text:
                    text = text.replace(find, put)
                    changed += 1
                open(os.path.join(directory, file), "w").write(text)
            assert changed, name
            disagreements = sum(
                run(binary, ["check", directory, os.path.join(fixtures, cases)]).count(" DISAGREE ")
                for cases in CASES[family]
            )
            accepted = sum(
                run(binary, ["hints", directory, os.path.join(fixtures, cases), case]).count(" program=ACCEPT ")
                for cases, case in ADVICE[family]
            )
        seen = disagreements + accepted > 0
        noticed += seen
        print(
            f'MUTATION check="{name}" programs_changed={changed} disagreements_with_the_circuit={disagreements} '
            f'bad_advice_accepted={accepted} noticed={"yes" if seen else "no"}'
            + (f' note="{note}"' if note and not seen else "")
        )
    print(f"SUMMARY removed={len(MUTATIONS)} noticed={noticed} not_noticed={len(MUTATIONS) - noticed}")


if __name__ == "__main__":
    main()
