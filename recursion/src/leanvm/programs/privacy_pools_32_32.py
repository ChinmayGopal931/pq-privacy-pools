# The Privacy Pools withdrawal for a state tree of up to 32 levels and an association-set tree of up to
# 32 levels. Written by gen_privacy_pools.py: change the generator, not this file.
from snark_lib import *

STATE_DEPTH = 32
ASP_DEPTH = 32
# A cell of two lanes is lo + Y * hi.
Y = f192(0, 1, 0)
Y_INV = f192(1, 0, 1)
# The bit the hash instruction XORs into lane 16, to cancel it in a block that is not the last.
END_BIT = 9223372036854775808
# The second block of y's preimage ends with the flag byte 0x00, then Keccak's padding byte 0x01, in lane 15.
FLAG_AND_PAD = f192(0, 256, 0)
# Bit 128 of the existing value: bit 0 of byte 15 of its word, in the second lane of the word's first cell.
BIT_128 = 1329227995784915872903807060280344576
# Coordinate i of a cell of 128 bits.
COORD = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144, 524288, 1048576, 2097152, 4194304, 8388608, 16777216, 33554432, 67108864, 134217728, 268435456, 536870912, 1073741824, 2147483648, 4294967296, 8589934592, 17179869184, 34359738368, 68719476736, 137438953472, 274877906944, 549755813888, 1099511627776, 2199023255552, 4398046511104, 8796093022208, 17592186044416, 35184372088832, 70368744177664, 140737488355328, 281474976710656, 562949953421312, 1125899906842624, 2251799813685248, 4503599627370496, 9007199254740992, 18014398509481984, 36028797018963968, 72057594037927936, 144115188075855872, 288230376151711744, 576460752303423488, 1152921504606846976, 2305843009213693952, 4611686018427387904, 9223372036854775808, 18446744073709551616, 36893488147419103232, 73786976294838206464, 147573952589676412928, 295147905179352825856, 590295810358705651712, 1180591620717411303424, 2361183241434822606848, 4722366482869645213696, 9444732965739290427392, 18889465931478580854784, 37778931862957161709568, 75557863725914323419136, 151115727451828646838272, 302231454903657293676544, 604462909807314587353088, 1208925819614629174706176, 2417851639229258349412352, 4835703278458516698824704, 9671406556917033397649408, 19342813113834066795298816, 38685626227668133590597632, 77371252455336267181195264, 154742504910672534362390528, 309485009821345068724781056, 618970019642690137449562112, 1237940039285380274899124224, 2475880078570760549798248448, 4951760157141521099596496896, 9903520314283042199192993792, 19807040628566084398385987584, 39614081257132168796771975168, 79228162514264337593543950336, 158456325028528675187087900672, 316912650057057350374175801344, 633825300114114700748351602688, 1267650600228229401496703205376, 2535301200456458802993406410752, 5070602400912917605986812821504, 10141204801825835211973625643008, 20282409603651670423947251286016, 40564819207303340847894502572032, 81129638414606681695789005144064, 162259276829213363391578010288128, 324518553658426726783156020576256, 649037107316853453566312041152512, 1298074214633706907132624082305024, 2596148429267413814265248164610048, 5192296858534827628530496329220096, 10384593717069655257060992658440192, 20769187434139310514121985316880384, 41538374868278621028243970633760768, 83076749736557242056487941267521536, 166153499473114484112975882535043072, 332306998946228968225951765070086144, 664613997892457936451903530140172288, 1329227995784915872903807060280344576, 2658455991569831745807614120560689152, 5316911983139663491615228241121378304, 10633823966279326983230456482242756608, 21267647932558653966460912964485513216, 42535295865117307932921825928971026432, 85070591730234615865843651857942052864, 170141183460469231731687303715884105728]
# The coordinate that holds integer bit k of a value below 2^128, in the low cell of its big-endian word.
CIDX = [120, 121, 122, 123, 124, 125, 126, 127, 112, 113, 114, 115, 116, 117, 118, 119, 104, 105, 106, 107, 108, 109, 110, 111, 96, 97, 98, 99, 100, 101, 102, 103, 88, 89, 90, 91, 92, 93, 94, 95, 80, 81, 82, 83, 84, 85, 86, 87, 72, 73, 74, 75, 76, 77, 78, 79, 64, 65, 66, 67, 68, 69, 70, 71, 56, 57, 58, 59, 60, 61, 62, 63, 48, 49, 50, 51, 52, 53, 54, 55, 40, 41, 42, 43, 44, 45, 46, 47, 32, 33, 34, 35, 36, 37, 38, 39, 24, 25, 26, 27, 28, 29, 30, 31, 16, 17, 18, 19, 20, 21, 22, 23, 8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7]
# COORD[CIDX[k]]: the weight of integer bit k in that cell.
WEIGHT = [1329227995784915872903807060280344576, 2658455991569831745807614120560689152, 5316911983139663491615228241121378304, 10633823966279326983230456482242756608, 21267647932558653966460912964485513216, 42535295865117307932921825928971026432, 85070591730234615865843651857942052864, 170141183460469231731687303715884105728, 5192296858534827628530496329220096, 10384593717069655257060992658440192, 20769187434139310514121985316880384, 41538374868278621028243970633760768, 83076749736557242056487941267521536, 166153499473114484112975882535043072, 332306998946228968225951765070086144, 664613997892457936451903530140172288, 20282409603651670423947251286016, 40564819207303340847894502572032, 81129638414606681695789005144064, 162259276829213363391578010288128, 324518553658426726783156020576256, 649037107316853453566312041152512, 1298074214633706907132624082305024, 2596148429267413814265248164610048, 79228162514264337593543950336, 158456325028528675187087900672, 316912650057057350374175801344, 633825300114114700748351602688, 1267650600228229401496703205376, 2535301200456458802993406410752, 5070602400912917605986812821504, 10141204801825835211973625643008, 309485009821345068724781056, 618970019642690137449562112, 1237940039285380274899124224, 2475880078570760549798248448, 4951760157141521099596496896, 9903520314283042199192993792, 19807040628566084398385987584, 39614081257132168796771975168, 1208925819614629174706176, 2417851639229258349412352, 4835703278458516698824704, 9671406556917033397649408, 19342813113834066795298816, 38685626227668133590597632, 77371252455336267181195264, 154742504910672534362390528, 4722366482869645213696, 9444732965739290427392, 18889465931478580854784, 37778931862957161709568, 75557863725914323419136, 151115727451828646838272, 302231454903657293676544, 604462909807314587353088, 18446744073709551616, 36893488147419103232, 73786976294838206464, 147573952589676412928, 295147905179352825856, 590295810358705651712, 1180591620717411303424, 2361183241434822606848, 72057594037927936, 144115188075855872, 288230376151711744, 576460752303423488, 1152921504606846976, 2305843009213693952, 4611686018427387904, 9223372036854775808, 281474976710656, 562949953421312, 1125899906842624, 2251799813685248, 4503599627370496, 9007199254740992, 18014398509481984, 36028797018963968, 1099511627776, 2199023255552, 4398046511104, 8796093022208, 17592186044416, 35184372088832, 70368744177664, 140737488355328, 4294967296, 8589934592, 17179869184, 34359738368, 68719476736, 137438953472, 274877906944, 549755813888, 16777216, 33554432, 67108864, 134217728, 268435456, 536870912, 1073741824, 2147483648, 65536, 131072, 262144, 524288, 1048576, 2097152, 4194304, 8388608, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 1, 2, 4, 8, 16, 32, 64, 128]


@inline
def nonzero(s):
    # 1 when the cell s is not zero, else 0. The hinted value is s's inverse, or anything when s is zero.
    inv = hint_witness("inverse")
    z = s * inv
    assert z * z == z
    assert s * z == s
    return z


def level(n0, n1):
    # One level of a lean incremental Merkle tree. The node is the right child when the bit of the leaf index is
    # 1. Where the sibling is zero the node stays as it is. The hash is computed in every case, as the circuit
    # computes it.
    bit = hint_witness("index_bit")
    assert bit * bit == bit
    s = StackBuf(2)
    hint_witness(s, "sibling")
    m0 = bit * (n0 + s[0])
    m1 = bit * (n1 + s[1])
    left = [n0 + m0, n1 + m1]
    right = [s[0] + m0, s[1] + m1]
    h = StackBuf(13)
    sha3(left, right, h, tail=[1, 0, 0, 0], final=0)
    z0 = nonzero(s[0])
    z1 = nonzero(s[1])
    present = z0 + z1 + z0 * z1
    o0 = n0 + present * (h[0] + n0)
    o1 = n1 + present * (h[1] + n1)
    return o0, o1


def path(l0, l1, depth: Const):
    # The root of the leaf's path.
    n0 = l0
    n1 = l1
    for i in unroll(0, depth):
        n0, n1 = level(n0, n1)
    return n0, n1


def value_bits(v, bits):
    # The cell v is the integer whose 128 bits are in `bits`: each is 0 or 1, and they rebuild v.
    acc = 0
    for i in unroll(0, 128):
        b = bits[GEN ** i]
        bits[GEN ** i] = b * b
        acc += b * COORD[i]
    assert acc == v
    return


def main():
    # Step 5. The withdrawn and the remaining value are below 2^128: each is the low cell of its word, bound
    # to 128 bits, and the high cell is the constant zero.
    withdrawn = hint_witness("withdrawn_value")
    wbits = HeapBuf(128)
    hint_decompose_bits(wbits, withdrawn, 128)
    value_bits(withdrawn, wbits)
    remaining = hint_witness("remaining_value")
    rbits = HeapBuf(128)
    hint_decompose_bits(rbits, remaining, 128)
    value_bits(remaining, rbits)
    # The existing value is their sum over the integers, 129 bits: a ripple-carry adder on the bits.
    carry = 0
    existing_lo = 0
    for k in unroll(0, 128):
        p = wbits[GEN ** CIDX[k]]
        q = rbits[GEN ** CIDX[k]]
        t = p + q
        existing_lo += (t + carry) * WEIGHT[k]
        carry = q + t * (q + carry)
    existing_hi = carry * BIT_128

    label = StackBuf(2)
    hint_witness(label, "label")
    existing_nullifier = StackBuf(2)
    hint_witness(existing_nullifier, "existing_nullifier")
    existing_secret = StackBuf(2)
    hint_witness(existing_secret, "existing_secret")
    new_nullifier = StackBuf(2)
    hint_witness(new_nullifier, "new_nullifier")
    new_secret = StackBuf(2)
    hint_witness(new_secret, "new_secret")
    # The context is public and enters the digest alone. Its four lanes are given one by one, because the
    # digest's second block does not start on a word boundary.
    context = StackBuf(4)
    hint_witness(context, "context_lanes")
    assert_in_k(context[0], context[1])
    assert_in_k(context[2], context[3])

    # Steps 1 and 2. The existing commitment and its nullifier hash.
    nullifier_hash = StackBuf(13)
    sha3(existing_nullifier, [1, 0], nullifier_hash, final=0)
    precommitment = StackBuf(13)
    sha3(existing_nullifier, existing_secret, precommitment, tail=[1, 0, 0, 0], final=0)
    commitment = StackBuf(13)
    sha3([existing_hi, existing_lo], label, commitment, tail=[precommitment[0], precommitment[1], 1, 0], final=0)
    # Step 3. The existing commitment is in the state tree.
    state_root_0, state_root_1 = path(commitment[0], commitment[1], STATE_DEPTH)
    # Step 4. The label is in the association-set tree.
    asp_root_0, asp_root_1 = path(label[0], label[1], ASP_DEPTH)

    # Steps 3 and 4, LessEqThan(6): each declared depth is six bits and at most the maximum.
    state_depth = StackBuf(6)
    hint_witness(state_depth, "state_depth_bits")
    for j in unroll(0, 6):
        b = state_depth[j]
        state_depth[j] = b * b
    state_above_e5 = state_depth[5]
    state_above_a4 = state_above_e5 * state_depth[4]
    state_above_e4 = state_above_e5 * (1 + state_depth[4])
    state_above_a3 = state_above_a4 + state_above_e4 * state_depth[3]
    state_above_e3 = state_above_e4 * (1 + state_depth[3])
    state_above_a2 = state_above_a3 + state_above_e3 * state_depth[2]
    state_above_e2 = state_above_e3 * (1 + state_depth[2])
    state_above_a1 = state_above_a2 + state_above_e2 * state_depth[1]
    state_above_e1 = state_above_e2 * (1 + state_depth[1])
    state_above_a0 = state_above_a1 + state_above_e1 * state_depth[0]
    state_above = state_above_a0
    assert state_above == 0
    # The depth's word is 31 zero bytes and the depth: the top byte of the word's last lane.
    state_depth_lane = state_depth[0] * 72057594037927936 + state_depth[1] * 144115188075855872 + state_depth[2] * 288230376151711744 + state_depth[3] * 576460752303423488 + state_depth[4] * 1152921504606846976 + state_depth[5] * 2305843009213693952
    asp_depth = StackBuf(6)
    hint_witness(asp_depth, "asp_depth_bits")
    for j in unroll(0, 6):
        b = asp_depth[j]
        asp_depth[j] = b * b
    asp_above_e5 = asp_depth[5]
    asp_above_a4 = asp_above_e5 * asp_depth[4]
    asp_above_e4 = asp_above_e5 * (1 + asp_depth[4])
    asp_above_a3 = asp_above_a4 + asp_above_e4 * asp_depth[3]
    asp_above_e3 = asp_above_e4 * (1 + asp_depth[3])
    asp_above_a2 = asp_above_a3 + asp_above_e3 * asp_depth[2]
    asp_above_e2 = asp_above_e3 * (1 + asp_depth[2])
    asp_above_a1 = asp_above_a2 + asp_above_e2 * asp_depth[1]
    asp_above_e1 = asp_above_e2 * (1 + asp_depth[1])
    asp_above_a0 = asp_above_a1 + asp_above_e1 * asp_depth[0]
    asp_above = asp_above_a0
    assert asp_above == 0
    # The depth's word is 31 zero bytes and the depth: the top byte of the word's last lane.
    asp_depth_lane = asp_depth[0] * 72057594037927936 + asp_depth[1] * 144115188075855872 + asp_depth[2] * 288230376151711744 + asp_depth[3] * 576460752303423488 + asp_depth[4] * 1152921504606846976 + asp_depth[5] * 2305843009213693952

    # Step 6. The existing and the new nullifier differ: one of their two cells differs, the prover says which.
    which = hint_witness("differing_cell")
    assert which * which == which
    d0 = existing_nullifier[0] + new_nullifier[0]
    d1 = existing_nullifier[1] + new_nullifier[1]
    differ = d0 + which * (d0 + d1)
    assert differ != 0

    # Steps 7 and 8. The new commitment.
    new_precommitment = StackBuf(13)
    sha3(new_nullifier, new_secret, new_precommitment, tail=[1, 0, 0, 0], final=0)
    new_commitment = StackBuf(13)
    sha3([0, remaining], label, new_commitment, tail=[new_precommitment[0], new_precommitment[1], 1, 0], final=0)

    # Step 9. y, the Keccak-256 of the eight public signals and the flag byte: 257 bytes, two blocks.
    # The first block is the first four words and the first lane of the fifth (the state depth's word, whose
    # first lane is zero). It is not the last block, so lane 16 holds END_BIT for the instruction to cancel.
    block = StackBuf(13)
    block[0] = new_commitment[0]
    block[1] = new_commitment[1]
    block[2] = nullifier_hash[0]
    block[3] = nullifier_hash[1]
    block[4] = 0
    block[5] = withdrawn
    block[6] = state_root_0
    block[7] = state_root_1
    block[8] = END_BIT
    for j in unroll(9, 13):
        block[j] = 0
    absorbed = StackBuf(13)
    sha3([0, 0], [0, 0], absorbed, state=block, final=0)
    # The second block starts eight bytes into the fifth word, so its cells pair lanes of different words. The
    # association-set root is split into its four lanes: each cell is lo + Y * hi with both parts in K.
    a0 = StackBuf(1)
    hint_f192_limbs(a0, asp_root_0)
    a1 = (asp_root_0 + a0[0]) * Y_INV
    assert_in_k(a0[0], a1)
    a2 = StackBuf(1)
    hint_f192_limbs(a2, asp_root_1)
    a3 = (asp_root_1 + a2[0]) * Y_INV
    assert_in_k(a2[0], a3)
    rest = StackBuf(8)
    rest[0] = 0
    rest[1] = state_depth_lane + Y * a0[0]
    rest[2] = a1 + Y * a2[0]
    rest[3] = a3
    rest[4] = 0
    rest[5] = asp_depth_lane + Y * context[0]
    rest[6] = context[1] + Y * context[2]
    rest[7] = context[3] + FLAG_AND_PAD
    digest = StackBuf(13)
    sha3(rest[0:2], rest[2:4], digest, state=absorbed, tail=rest[4:8], final=0)

    # The public input is y.
    p = GEN ** 0
    p[1] = digest[0]
    p[GEN] = digest[1]
    return
