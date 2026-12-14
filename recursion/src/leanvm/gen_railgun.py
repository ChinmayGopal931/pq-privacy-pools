#!/usr/bin/env python3
"""Write the RAILGUN transfer as a program for leanVM's Keccak VM (leanVM at commit 9d50c92a3).

Usage: gen_railgun.py <inputs> <outputs> <depth> > railgun_<inputs>_<outputs>_<depth>.py

The output is a program in leanVM's zkDSL. It is the statement of ../../../circuits/README.md, "RAILGUN transfer",
hash for hash:

    publicKey       = Keccak256(spendingKey)                               1 permutation
    masterPublicKey = Keccak256(publicKey | nullifyingKey)                 1
    for each input:
      nullifier     = Keccak256(nullifyingKey | leafIndex)                 1
      notePublicKey = Keccak256(masterPublicKey | random)                  1
      commitment    = Keccak256(notePublicKey | token | value)             1
      root          = fixed-depth path of the commitment                   1 a level
    for each output:
      commitmentOut = Keccak256(notePublicKeyOut | token | valueOut)       1
    y = Keccak256(merkleRoot | boundParamsHash | nullifiers | commitmentsOut | 0x00)    2

and its checks: every input's path reaches the first input's root; each output value is below 2^120; the input
values and the output values have the same sum over the integers. The public input is y alone.

Two things differ from the dedicated circuit, and neither changes which witnesses are accepted.

1. An input value is a full word in the circuit, and the balance then forces it below 2^128, because the outputs
   sum to less than 2^128. Here the high half of an input value's word is asserted to be zero, and the balance is
   checked on the low halves.
2. The first proof's verifier needs at least 65 rows in the hash table (leanPCS, `Shape::validate`). This
   statement has fewer permutations, so the program ends with permutations of a constant whose results nothing
   reads. They are counted and reported apart.

`gen_privacy_pools.py` explains how the VM's hash instruction is made to compute Keccak-256.
"""
import sys

MIN_HASH_ROWS = 65


def cidx(k):
    byte = 31 - k // 8
    return 8 * (byte - 16) + k % 8


def permutations(inputs, outputs, depth):
    return 2 + inputs * (3 + depth) + outputs + 2


def program(inputs, outputs, depth):
    words = 2 + inputs + outputs
    assert inputs >= 1 and outputs >= 1 and 1 <= depth <= 32
    assert 5 <= words <= 8, "the digest's layout below is for a preimage of two blocks"
    own = permutations(inputs, outputs, depth)
    extra = max(0, MIN_HASH_ROWS - own)
    out = []
    w = out.append
    w(f"# The RAILGUN transfer with {inputs} input(s) and {outputs} outputs, for a tree of {depth} levels.")
    w("# Written by gen_railgun.py: change the generator, not this file.")
    w(f"# Keccak-f permutations of the statement: {own}. Permutations added to reach {MIN_HASH_ROWS} rows: {extra}.")
    w("from snark_lib import *")
    w("")
    w("Y = f192(0, 1, 0)")
    w("Y_INV = f192(1, 0, 1)")
    w(f"END_BIT = {0x80 << 56}")
    w("FLAG_AND_PAD = f192(0, 256, 0)")
    w("# The coordinate that holds integer bit k of a value below 2^128, in the low cell of its big-endian word,")
    w("# and that coordinate's weight in the cell.")
    w("CIDX = [" + ", ".join(str(cidx(k)) for k in range(128)) + "]")
    w("WEIGHT = [" + ", ".join(str(1 << cidx(k)) for k in range(128)) + "]")
    w("# Bit k of a leaf index in the last lane of its word.")
    w("INDEX_WEIGHT = [" + ", ".join(str(1 << (8 * (7 - k // 8) + k % 8)) for k in range(depth)) + "]")
    w("# Bit k of an integer of up to 131 bits packed into one field element, to compare two sums.")
    w("PACK = [" + ", ".join([str(1 << k) for k in range(128)] + [f"f192(0, 0, {1 << k})" for k in range(3)]) + "]")
    w("")
    w("")
    w("def level(n0, n1, bit):")
    w("    # One level of a fixed-depth Merkle tree. The node is the right child when bit is 1.")
    w("    s = StackBuf(2)")
    w("    hint_witness(s, \"path_element\")")
    w("    m0 = bit * (n0 + s[0])")
    w("    m1 = bit * (n1 + s[1])")
    w("    left = [n0 + m0, n1 + m1]")
    w("    right = [s[0] + m0, s[1] + m1]")
    w("    h = StackBuf(13)")
    w("    sha3(left, right, h, tail=[1, 0, 0, 0], final=0)")
    w("    return h[0], h[1]")
    w("")
    w("")
    w("def main():")
    w("    token = StackBuf(2)")
    w("    hint_witness(token, \"token\")")
    w("    spending_key = StackBuf(2)")
    w("    hint_witness(spending_key, \"spending_key\")")
    w("    nullifying_key = StackBuf(2)")
    w("    hint_witness(nullifying_key, \"nullifying_key\")")
    w("    bound_params_hash = StackBuf(2)")
    w("    hint_witness(bound_params_hash, \"bound_params_hash\")")
    w("")
    w("    # In place of the signature check: the prover knows the key behind the public key. Then step 4.")
    w("    public_key = StackBuf(13)")
    w("    sha3(spending_key, [1, 0], public_key, final=0)")
    w("    master_public_key = StackBuf(13)")
    w("    sha3(public_key[0:2], nullifying_key, master_public_key, tail=[1, 0, 0, 0], final=0)")

    def value(name, stream, bits):
        # The low cell of a value's word, bound to `bits` integer bits that are each 0 or 1.
        w(f"    {name} = hint_witness(\"{stream}\")")
        w(f"    {name}_bits = StackBuf(128)")
        w(f"    hint_decompose_bits({name}_bits, {name}, 128)")
        w(f"    {name}_acc = 0")
        w(f"    for k in unroll(0, {bits}):")
        w(f"        b = {name}_bits[CIDX[k]]")
        w(f"        {name}_bits[CIDX[k]] = b * b")
        w(f"        {name}_acc += b * WEIGHT[k]")
        w(f"    assert {name}_acc == {name}")
        return (lambda k: f"{name}_bits[CIDX[{k}]]", bits)

    def add(name, a, b):
        # The sum of two integers given by their bits, one bit wider than the wider: no wrap.
        (abit, awidth), (bbit, bwidth) = a, b
        if awidth < bwidth:
            (abit, awidth), (bbit, bwidth) = (bbit, bwidth), (abit, awidth)
        w(f"    {name} = StackBuf({awidth + 1})")
        w(f"    {name}_carry = 0")
        w(f"    for k in unroll(0, {bwidth}):")
        w(f"        p = {abit('k')}")
        w(f"        q = {bbit('k')}")
        w("        t = p + q")
        w(f"        {name}[k] = t + {name}_carry")
        w(f"        {name}_carry = q + t * (q + {name}_carry)")
        if awidth > bwidth:
            w(f"    for k in unroll({bwidth}, {awidth}):")
            w(f"        p = {abit('k')}")
            w(f"        {name}[k] = p + {name}_carry")
            w(f"        {name}_carry = p * {name}_carry")
        w(f"    {name}[{awidth}] = {name}_carry")
        return (lambda k: f"{name}[{k}]", awidth + 1)

    def packed(name, a):
        abit, awidth = a
        assert awidth <= 131
        w(f"    {name} = 0")
        w(f"    for k in unroll(0, {awidth}):")
        w(f"        {name} += {abit('k')} * PACK[k]")

    nullifiers, sum_in = [], None
    for i in range(inputs):
        w("")
        w(f"    # Input {i}. The bits of its leaf index, each 0 or 1.")
        w(f"    index_{i} = StackBuf({depth})")
        w(f"    hint_witness(index_{i}, \"leaf_index_bits\")")
        w(f"    index_{i}_lane = 0")
        w(f"    for k in unroll(0, {depth}):")
        w(f"        b = index_{i}[k]")
        w(f"        index_{i}[k] = b * b")
        w(f"        index_{i}_lane += b * INDEX_WEIGHT[k]")
        w("    # Step 3. The nullifier of the note's position: the index as a word.")
        w(f"    nullifier_{i} = StackBuf(13)")
        w(f"    sha3(nullifying_key, [0, Y * index_{i}_lane], nullifier_{i}, tail=[1, 0, 0, 0], final=0)")
        w("    # Step 5. The note public key, the commitment and its Merkle path.")
        w(f"    random_{i} = StackBuf(2)")
        w(f"    hint_witness(random_{i}, \"random\")")
        w(f"    value_in_{i}_high = hint_witness(\"input_value_high\")")
        w(f"    assert value_in_{i}_high == 0")
        bits = value(f"value_in_{i}", "input_value", 128)
        w(f"    npk_{i} = StackBuf(13)")
        w(f"    sha3(master_public_key[0:2], random_{i}, npk_{i}, tail=[1, 0, 0, 0], final=0)")
        w(f"    commitment_{i} = StackBuf(13)")
        w(f"    sha3(npk_{i}[0:2], token, commitment_{i}, tail=[value_in_{i}_high, value_in_{i}, 1, 0], final=0)")
        w(f"    root_{i}_0 = commitment_{i}[0]")
        w(f"    root_{i}_1 = commitment_{i}[1]")
        w(f"    for l in unroll(0, {depth}):")
        w(f"        root_{i}_0, root_{i}_1 = level(root_{i}_0, root_{i}_1, index_{i}[l])")
        if i > 0:
            w("    # Every input's path reaches the first input's root.")
            w(f"    assert root_{i}_0 == root_0_0")
            w(f"    assert root_{i}_1 == root_0_1")
        nullifiers.append(f"nullifier_{i}")
        sum_in = bits if sum_in is None else add(f"sum_in_{i}", sum_in, bits)

    commitments, sum_out = [], None
    for j in range(outputs):
        w("")
        w(f"    # Output {j}. Step 6: its value is below 2^120. Step 7: its commitment.")
        w(f"    npk_out_{j} = StackBuf(2)")
        w(f"    hint_witness(npk_out_{j}, \"output_npk\")")
        bits = value(f"value_out_{j}", "output_value", 120)
        w(f"    commitment_out_{j} = StackBuf(13)")
        w(f"    sha3(npk_out_{j}, token, commitment_out_{j}, tail=[0, value_out_{j}, 1, 0], final=0)")
        commitments.append(f"commitment_out_{j}")
        sum_out = bits if sum_out is None else add(f"sum_out_{j}", sum_out, bits)

    w("")
    w("    # Step 8. The balance, over the integers.")
    packed("total_in", sum_in)
    packed("total_out", sum_out)
    w("    assert total_in == total_out")
    w("")
    w(f"    # Step 1. y, the Keccak-256 of the {words} public signals and the flag byte: {32 * words + 1} bytes, two blocks.")
    signal = [("root_0_0", "root_0_1"), ("bound_params_hash[0]", "bound_params_hash[1]")]
    signal += [(f"{name}[0]", f"{name}[1]") for name in nullifiers + commitments]
    w("    # The first block is the first four words and the first lane of the fifth. It is not the last block, so")
    w("    # lane 16 also holds END_BIT for the instruction to cancel. Each later word is split into its four lanes:")
    w("    # a cell is lo + Y * hi with both parts in K.")
    lanes = []
    for n, (c0, c1) in enumerate(signal[4:], start=4):
        for half, cell in enumerate((c0, c1)):
            name = f"w{n}_{2 * half}"
            w(f"    {name} = StackBuf(1)")
            w(f"    hint_f192_limbs({name}, {cell})")
            w(f"    w{n}_{2 * half + 1} = ({cell} + {name}[0]) * Y_INV")
            w(f"    assert_in_k({name}[0], w{n}_{2 * half + 1})")
            lanes += [f"{name}[0]", f"w{n}_{2 * half + 1}"]
    w("    block = StackBuf(13)")
    for n in range(4):
        w(f"    block[{2 * n}] = {signal[n][0]}")
        w(f"    block[{2 * n + 1}] = {signal[n][1]}")
    w(f"    block[8] = {lanes[0]} + END_BIT")
    w("    for j in unroll(9, 13):")
    w("        block[j] = 0")
    w("    absorbed = StackBuf(13)")
    w("    sha3([0, 0], [0, 0], absorbed, state=block, final=0)")
    w("    # The second block: the remaining lanes, then the flag byte 0x00 and Keccak's padding byte 0x01.")
    rest = lanes[1:]
    assert len(rest) % 2 == 1 and len(rest) < 16
    w("    rest = StackBuf(8)")
    for cell in range(8):
        lo = rest[2 * cell] if 2 * cell < len(rest) else None
        hi = rest[2 * cell + 1] if 2 * cell + 1 < len(rest) else None
        if lo is None:
            w(f"    rest[{cell}] = 0")
        elif hi is None:
            w(f"    rest[{cell}] = {lo} + FLAG_AND_PAD")
        else:
            w(f"    rest[{cell}] = {lo} + Y * {hi}")
    w("    digest = StackBuf(13)")
    w("    sha3(rest[0:2], rest[2:4], digest, state=absorbed, tail=rest[4:8], final=0)")
    if extra:
        w("")
        w(f"    # {extra} permutations of a constant, read by nothing: the hash table then has {own + extra} rows.")
        w(f"    for j in unroll(0, {extra}):")
        w("        unused = StackBuf(13)")
        w("        sha3([0, 0], [0, 0], unused, final=0)")
    w("")
    w("    # The public input is y.")
    w("    p = GEN ** 0")
    w("    p[1] = digest[0]")
    w("    p[GEN] = digest[1]")
    w("    return")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.stdout.write(program(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])))
