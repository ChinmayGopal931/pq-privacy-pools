#!/usr/bin/env python3
"""Write the Privacy Pools withdrawal as a program for leanVM's Keccak VM (leanVM at commit 9d50c92a3).

Usage: gen_privacy_pools.py <state depth> <association-set depth> > privacy_pools_<s>_<a>.py

The output is a program in leanVM's zkDSL (crates/lean_compiler/zkDSL.md in the leanVM tree). It is the statement
of ../../../circuits/README.md, "Privacy Pools withdrawal", hash for hash:

    existingNullifierHash = Keccak256(existingNullifier)                           1 permutation
    precommitment         = Keccak256(existingNullifier | existingSecret)          1
    commitment            = Keccak256(existingValue | label | precommitment)       1
    stateRoot             = lean-tree path of the commitment                       1 a level
    ASPRoot               = lean-tree path of the label                            1 a level
    newPrecommitment      = Keccak256(newNullifier | newSecret)                    1
    newCommitmentHash     = Keccak256(remainingValue | label | newPrecommitment)   1
    y = Keccak256(newCommitmentHash | existingNullifierHash | withdrawnValue | stateRoot | stateTreeDepth |
                  ASPRoot | ASPTreeDepth | context | 0x00)                         2 (257 bytes)

and its checks: withdrawnValue and remainingValue below 2^128 and existingValue their integer sum; both declared
depths at most the maximum; existingNullifier different from newNullifier; a tree level keeps its node where the
sibling is zero. The program's public input is y alone (32 bytes): the VM has two public cells of 16 bytes.

How the VM's hash instruction gives Keccak-256. The instruction is one Keccak-f[1600] permutation of thirteen
memory cells (25 lanes of 64 bits: lanes 0 to 15 two a cell, lane 16 alone, lanes 17 to 24 two a cell), after
XORing the bit 0x80 into the last byte of lane 16. That bit is the last bit of Keccak's padding in a final block.
The zkDSL's own padding byte is SHA3's 0x06, so the program never uses it: every call is written with `final=0`
(no padding added by the compiler) and the program places Keccak-256's 0x01 itself. In the one hash longer than
a block, the first block must not carry the 0x80 bit, so the program puts 0x80 there itself and the instruction's
XOR cancels it.

A 32-byte word is two cells: bytes 0 to 15 and bytes 16 to 31, each cell two little-endian lanes.

In the dedicated circuit a failed check sets a flag byte at the end of y's preimage. Here a failed check is a
failed assertion: the run has no valid execution, and the flag byte is the constant zero.
"""
import sys


def cidx(k):
    """Where integer bit k (0 the least significant) of a value below 2^128 sits in the low cell of its word.

    The word holds the integer big-endian, so bit k is bit k % 8 of byte 31 - k // 8. The cell holds bytes 16 to
    31 as two little-endian lanes: coordinate 8 * (byte - 16) + k % 8.
    """
    byte = 31 - k // 8
    return 8 * (byte - 16) + k % 8


def above_code(bits, maximum, out):
    """Lines that set `out` to 1 when the six-bit integer `bits` is above the constant `maximum`, else 0.

    The circuit's `Cs::above`: scanning from the top bit, the integer is above as soon as it has a one where the
    maximum has a zero while every higher bit agrees. Those events exclude one another, so their OR is their sum.
    """
    lines = []
    above, equal = None, None
    for k in reversed(range(6)):
        bit = f"{bits}[{k}]"
        if (maximum >> k) & 1 == 0:
            here = bit if equal is None else f"{equal} * {bit}"
            name = f"{out}_a{k}"
            lines.append(f"{name} = {here}" if above is None else f"{name} = {above} + {here}")
            above = name
            name = f"{out}_e{k}"
            lines.append(f"{name} = 1 + {bit}" if equal is None else f"{name} = {equal} * (1 + {bit})")
            equal = name
        else:
            name = f"{out}_e{k}"
            lines.append(f"{name} = {bit}" if equal is None else f"{name} = {equal} * {bit}")
            equal = name
    # Drop the agreement terms that nothing reads: those after the last zero bit of the maximum.
    while lines and "_e" in lines[-1].split(" = ")[0]:
        lines.pop()
    lines.append(f"{out} = {above}" if above is not None else f"{out} = 0")
    return lines


def program(state_depth, asp_depth):
    assert 1 <= state_depth <= 32 and 1 <= asp_depth <= 32
    coord = ", ".join(str(1 << i) for i in range(128))
    cidx_list = ", ".join(str(cidx(k)) for k in range(128))
    weight_list = ", ".join(str(1 << cidx(k)) for k in range(128))
    depth_weights = " + ".join(f"{{b}}[{j}] * {1 << (56 + j)}" for j in range(6))
    out = []
    w = out.append
    w(f"# The Privacy Pools withdrawal for a state tree of up to {state_depth} levels and an association-set tree of up to")
    w(f"# {asp_depth} levels. Written by gen_privacy_pools.py: change the generator, not this file.")
    w("from snark_lib import *")
    w("")
    w(f"STATE_DEPTH = {state_depth}")
    w(f"ASP_DEPTH = {asp_depth}")
    w("# A cell of two lanes is lo + Y * hi.")
    w("Y = f192(0, 1, 0)")
    w("Y_INV = f192(1, 0, 1)")
    w("# The bit the hash instruction XORs into lane 16, to cancel it in a block that is not the last.")
    w(f"END_BIT = {0x80 << 56}")
    w("# The second block of y's preimage ends with the flag byte 0x00, then Keccak's padding byte 0x01, in lane 15.")
    w("FLAG_AND_PAD = f192(0, 256, 0)")
    w("# Bit 128 of the existing value: bit 0 of byte 15 of its word, in the second lane of the word's first cell.")
    w(f"BIT_128 = {1 << 120}")
    w("# Coordinate i of a cell of 128 bits.")
    w(f"COORD = [{coord}]")
    w("# The coordinate that holds integer bit k of a value below 2^128, in the low cell of its big-endian word.")
    w(f"CIDX = [{cidx_list}]")
    w("# COORD[CIDX[k]]: the weight of integer bit k in that cell.")
    w(f"WEIGHT = [{weight_list}]")
    w("")
    w("")
    w("@inline")
    w("def nonzero(s):")
    w("    # 1 when the cell s is not zero, else 0. The hinted value is s's inverse, or anything when s is zero.")
    w("    inv = hint_witness(\"inverse\")")
    w("    z = s * inv")
    w("    assert z * z == z")
    w("    assert s * z == s")
    w("    return z")
    w("")
    w("")
    w("def level(n0, n1):")
    w("    # One level of a lean incremental Merkle tree. The node is the right child when the bit of the leaf index is")
    w("    # 1. Where the sibling is zero the node stays as it is. The hash is computed in every case, as the circuit")
    w("    # computes it.")
    w("    bit = hint_witness(\"index_bit\")")
    w("    assert bit * bit == bit")
    w("    s = StackBuf(2)")
    w("    hint_witness(s, \"sibling\")")
    w("    m0 = bit * (n0 + s[0])")
    w("    m1 = bit * (n1 + s[1])")
    w("    left = [n0 + m0, n1 + m1]")
    w("    right = [s[0] + m0, s[1] + m1]")
    w("    h = StackBuf(13)")
    w("    sha3(left, right, h, tail=[1, 0, 0, 0], final=0)")
    w("    z0 = nonzero(s[0])")
    w("    z1 = nonzero(s[1])")
    w("    present = z0 + z1 + z0 * z1")
    w("    o0 = n0 + present * (h[0] + n0)")
    w("    o1 = n1 + present * (h[1] + n1)")
    w("    return o0, o1")
    w("")
    w("")
    w("def path(l0, l1, depth: Const):")
    w("    # The root of the leaf's path.")
    w("    n0 = l0")
    w("    n1 = l1")
    w("    for i in unroll(0, depth):")
    w("        n0, n1 = level(n0, n1)")
    w("    return n0, n1")
    w("")
    w("")
    w("def value_bits(v, bits):")
    w("    # The cell v is the integer whose 128 bits are in `bits`: each is 0 or 1, and they rebuild v.")
    w("    acc = 0")
    w("    for i in unroll(0, 128):")
    w("        b = bits[GEN ** i]")
    w("        bits[GEN ** i] = b * b")
    w("        acc += b * COORD[i]")
    w("    assert acc == v")
    w("    return")
    w("")
    w("")
    w("def main():")
    w("    # Step 5. The withdrawn and the remaining value are below 2^128: each is the low cell of its word, bound")
    w("    # to 128 bits, and the high cell is the constant zero.")
    w("    withdrawn = hint_witness(\"withdrawn_value\")")
    w("    wbits = HeapBuf(128)")
    w("    hint_decompose_bits(wbits, withdrawn, 128)")
    w("    value_bits(withdrawn, wbits)")
    w("    remaining = hint_witness(\"remaining_value\")")
    w("    rbits = HeapBuf(128)")
    w("    hint_decompose_bits(rbits, remaining, 128)")
    w("    value_bits(remaining, rbits)")
    w("    # The existing value is their sum over the integers, 129 bits: a ripple-carry adder on the bits.")
    w("    carry = 0")
    w("    existing_lo = 0")
    w("    for k in unroll(0, 128):")
    w("        p = wbits[GEN ** CIDX[k]]")
    w("        q = rbits[GEN ** CIDX[k]]")
    w("        t = p + q")
    w("        existing_lo += (t + carry) * WEIGHT[k]")
    w("        carry = q + t * (q + carry)")
    w("    existing_hi = carry * BIT_128")
    w("")
    w("    label = StackBuf(2)")
    w("    hint_witness(label, \"label\")")
    w("    existing_nullifier = StackBuf(2)")
    w("    hint_witness(existing_nullifier, \"existing_nullifier\")")
    w("    existing_secret = StackBuf(2)")
    w("    hint_witness(existing_secret, \"existing_secret\")")
    w("    new_nullifier = StackBuf(2)")
    w("    hint_witness(new_nullifier, \"new_nullifier\")")
    w("    new_secret = StackBuf(2)")
    w("    hint_witness(new_secret, \"new_secret\")")
    w("    # The context is public and enters the digest alone. Its four lanes are given one by one, because the")
    w("    # digest's second block does not start on a word boundary.")
    w("    context = StackBuf(4)")
    w("    hint_witness(context, \"context_lanes\")")
    w("    assert_in_k(context[0], context[1])")
    w("    assert_in_k(context[2], context[3])")
    w("")
    w("    # Steps 1 and 2. The existing commitment and its nullifier hash.")
    w("    nullifier_hash = StackBuf(13)")
    w("    sha3(existing_nullifier, [1, 0], nullifier_hash, final=0)")
    w("    precommitment = StackBuf(13)")
    w("    sha3(existing_nullifier, existing_secret, precommitment, tail=[1, 0, 0, 0], final=0)")
    w("    commitment = StackBuf(13)")
    w("    sha3([existing_hi, existing_lo], label, commitment, tail=[precommitment[0], precommitment[1], 1, 0], final=0)")
    w("    # Step 3. The existing commitment is in the state tree.")
    w("    state_root_0, state_root_1 = path(commitment[0], commitment[1], STATE_DEPTH)")
    w("    # Step 4. The label is in the association-set tree.")
    w("    asp_root_0, asp_root_1 = path(label[0], label[1], ASP_DEPTH)")
    w("")
    w("    # Steps 3 and 4, LessEqThan(6): each declared depth is six bits and at most the maximum.")
    for tag, maximum in (("state", state_depth), ("asp", asp_depth)):
        w(f"    {tag}_depth = StackBuf(6)")
        w(f"    hint_witness({tag}_depth, \"{tag}_depth_bits\")")
        w("    for j in unroll(0, 6):")
        w(f"        b = {tag}_depth[j]")
        w(f"        {tag}_depth[j] = b * b")
        for line in above_code(f"{tag}_depth", maximum, f"{tag}_above"):
            w("    " + line)
        w(f"    assert {tag}_above == 0")
        w(f"    # The depth's word is 31 zero bytes and the depth: the top byte of the word's last lane.")
        w(f"    {tag}_depth_lane = " + depth_weights.format(b=f"{tag}_depth"))
    w("")
    w("    # Step 6. The existing and the new nullifier differ: one of their two cells differs, the prover says which.")
    w("    which = hint_witness(\"differing_cell\")")
    w("    assert which * which == which")
    w("    d0 = existing_nullifier[0] + new_nullifier[0]")
    w("    d1 = existing_nullifier[1] + new_nullifier[1]")
    w("    differ = d0 + which * (d0 + d1)")
    w("    assert differ != 0")
    w("")
    w("    # Steps 7 and 8. The new commitment.")
    w("    new_precommitment = StackBuf(13)")
    w("    sha3(new_nullifier, new_secret, new_precommitment, tail=[1, 0, 0, 0], final=0)")
    w("    new_commitment = StackBuf(13)")
    w("    sha3([0, remaining], label, new_commitment, tail=[new_precommitment[0], new_precommitment[1], 1, 0], final=0)")
    w("")
    w("    # Step 9. y, the Keccak-256 of the eight public signals and the flag byte: 257 bytes, two blocks.")
    w("    # The first block is the first four words and the first lane of the fifth (the state depth's word, whose")
    w("    # first lane is zero). It is not the last block, so lane 16 holds END_BIT for the instruction to cancel.")
    w("    block = StackBuf(13)")
    w("    block[0] = new_commitment[0]")
    w("    block[1] = new_commitment[1]")
    w("    block[2] = nullifier_hash[0]")
    w("    block[3] = nullifier_hash[1]")
    w("    block[4] = 0")
    w("    block[5] = withdrawn")
    w("    block[6] = state_root_0")
    w("    block[7] = state_root_1")
    w("    block[8] = END_BIT")
    w("    for j in unroll(9, 13):")
    w("        block[j] = 0")
    w("    absorbed = StackBuf(13)")
    w("    sha3([0, 0], [0, 0], absorbed, state=block, final=0)")
    w("    # The second block starts eight bytes into the fifth word, so its cells pair lanes of different words. The")
    w("    # association-set root is split into its four lanes: each cell is lo + Y * hi with both parts in K.")
    w("    a0 = StackBuf(1)")
    w("    hint_f192_limbs(a0, asp_root_0)")
    w("    a1 = (asp_root_0 + a0[0]) * Y_INV")
    w("    assert_in_k(a0[0], a1)")
    w("    a2 = StackBuf(1)")
    w("    hint_f192_limbs(a2, asp_root_1)")
    w("    a3 = (asp_root_1 + a2[0]) * Y_INV")
    w("    assert_in_k(a2[0], a3)")
    w("    rest = StackBuf(8)")
    w("    rest[0] = 0")
    w("    rest[1] = state_depth_lane + Y * a0[0]")
    w("    rest[2] = a1 + Y * a2[0]")
    w("    rest[3] = a3")
    w("    rest[4] = 0")
    w("    rest[5] = asp_depth_lane + Y * context[0]")
    w("    rest[6] = context[1] + Y * context[2]")
    w("    rest[7] = context[3] + FLAG_AND_PAD")
    w("    digest = StackBuf(13)")
    w("    sha3(rest[0:2], rest[2:4], digest, state=absorbed, tail=rest[4:8], final=0)")
    w("")
    w("    # The public input is y.")
    w("    p = GEN ** 0")
    w("    p[1] = digest[0]")
    w("    p[GEN] = digest[1]")
    w("    return")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    sys.stdout.write(program(int(sys.argv[1]), int(sys.argv[2])))
