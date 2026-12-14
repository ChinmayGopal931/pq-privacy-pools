# The RAILGUN transfer with 2 input(s) and 2 outputs, for a tree of 16 levels.
# Written by gen_railgun.py: change the generator, not this file.
# Keccak-f permutations of the statement: 44. Permutations added to reach 65 rows: 21.
from snark_lib import *

Y = f192(0, 1, 0)
Y_INV = f192(1, 0, 1)
END_BIT = 9223372036854775808
FLAG_AND_PAD = f192(0, 256, 0)
# The coordinate that holds integer bit k of a value below 2^128, in the low cell of its big-endian word,
# and that coordinate's weight in the cell.
CIDX = [120, 121, 122, 123, 124, 125, 126, 127, 112, 113, 114, 115, 116, 117, 118, 119, 104, 105, 106, 107, 108, 109, 110, 111, 96, 97, 98, 99, 100, 101, 102, 103, 88, 89, 90, 91, 92, 93, 94, 95, 80, 81, 82, 83, 84, 85, 86, 87, 72, 73, 74, 75, 76, 77, 78, 79, 64, 65, 66, 67, 68, 69, 70, 71, 56, 57, 58, 59, 60, 61, 62, 63, 48, 49, 50, 51, 52, 53, 54, 55, 40, 41, 42, 43, 44, 45, 46, 47, 32, 33, 34, 35, 36, 37, 38, 39, 24, 25, 26, 27, 28, 29, 30, 31, 16, 17, 18, 19, 20, 21, 22, 23, 8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7]
WEIGHT = [1329227995784915872903807060280344576, 2658455991569831745807614120560689152, 5316911983139663491615228241121378304, 10633823966279326983230456482242756608, 21267647932558653966460912964485513216, 42535295865117307932921825928971026432, 85070591730234615865843651857942052864, 170141183460469231731687303715884105728, 5192296858534827628530496329220096, 10384593717069655257060992658440192, 20769187434139310514121985316880384, 41538374868278621028243970633760768, 83076749736557242056487941267521536, 166153499473114484112975882535043072, 332306998946228968225951765070086144, 664613997892457936451903530140172288, 20282409603651670423947251286016, 40564819207303340847894502572032, 81129638414606681695789005144064, 162259276829213363391578010288128, 324518553658426726783156020576256, 649037107316853453566312041152512, 1298074214633706907132624082305024, 2596148429267413814265248164610048, 79228162514264337593543950336, 158456325028528675187087900672, 316912650057057350374175801344, 633825300114114700748351602688, 1267650600228229401496703205376, 2535301200456458802993406410752, 5070602400912917605986812821504, 10141204801825835211973625643008, 309485009821345068724781056, 618970019642690137449562112, 1237940039285380274899124224, 2475880078570760549798248448, 4951760157141521099596496896, 9903520314283042199192993792, 19807040628566084398385987584, 39614081257132168796771975168, 1208925819614629174706176, 2417851639229258349412352, 4835703278458516698824704, 9671406556917033397649408, 19342813113834066795298816, 38685626227668133590597632, 77371252455336267181195264, 154742504910672534362390528, 4722366482869645213696, 9444732965739290427392, 18889465931478580854784, 37778931862957161709568, 75557863725914323419136, 151115727451828646838272, 302231454903657293676544, 604462909807314587353088, 18446744073709551616, 36893488147419103232, 73786976294838206464, 147573952589676412928, 295147905179352825856, 590295810358705651712, 1180591620717411303424, 2361183241434822606848, 72057594037927936, 144115188075855872, 288230376151711744, 576460752303423488, 1152921504606846976, 2305843009213693952, 4611686018427387904, 9223372036854775808, 281474976710656, 562949953421312, 1125899906842624, 2251799813685248, 4503599627370496, 9007199254740992, 18014398509481984, 36028797018963968, 1099511627776, 2199023255552, 4398046511104, 8796093022208, 17592186044416, 35184372088832, 70368744177664, 140737488355328, 4294967296, 8589934592, 17179869184, 34359738368, 68719476736, 137438953472, 274877906944, 549755813888, 16777216, 33554432, 67108864, 134217728, 268435456, 536870912, 1073741824, 2147483648, 65536, 131072, 262144, 524288, 1048576, 2097152, 4194304, 8388608, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 1, 2, 4, 8, 16, 32, 64, 128]
# Bit k of a leaf index in the last lane of its word.
INDEX_WEIGHT = [72057594037927936, 144115188075855872, 288230376151711744, 576460752303423488, 1152921504606846976, 2305843009213693952, 4611686018427387904, 9223372036854775808, 281474976710656, 562949953421312, 1125899906842624, 2251799813685248, 4503599627370496, 9007199254740992, 18014398509481984, 36028797018963968]
# Bit k of an integer of up to 131 bits packed into one field element, to compare two sums.
PACK = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144, 524288, 1048576, 2097152, 4194304, 8388608, 16777216, 33554432, 67108864, 134217728, 268435456, 536870912, 1073741824, 2147483648, 4294967296, 8589934592, 17179869184, 34359738368, 68719476736, 137438953472, 274877906944, 549755813888, 1099511627776, 2199023255552, 4398046511104, 8796093022208, 17592186044416, 35184372088832, 70368744177664, 140737488355328, 281474976710656, 562949953421312, 1125899906842624, 2251799813685248, 4503599627370496, 9007199254740992, 18014398509481984, 36028797018963968, 72057594037927936, 144115188075855872, 288230376151711744, 576460752303423488, 1152921504606846976, 2305843009213693952, 4611686018427387904, 9223372036854775808, 18446744073709551616, 36893488147419103232, 73786976294838206464, 147573952589676412928, 295147905179352825856, 590295810358705651712, 1180591620717411303424, 2361183241434822606848, 4722366482869645213696, 9444732965739290427392, 18889465931478580854784, 37778931862957161709568, 75557863725914323419136, 151115727451828646838272, 302231454903657293676544, 604462909807314587353088, 1208925819614629174706176, 2417851639229258349412352, 4835703278458516698824704, 9671406556917033397649408, 19342813113834066795298816, 38685626227668133590597632, 77371252455336267181195264, 154742504910672534362390528, 309485009821345068724781056, 618970019642690137449562112, 1237940039285380274899124224, 2475880078570760549798248448, 4951760157141521099596496896, 9903520314283042199192993792, 19807040628566084398385987584, 39614081257132168796771975168, 79228162514264337593543950336, 158456325028528675187087900672, 316912650057057350374175801344, 633825300114114700748351602688, 1267650600228229401496703205376, 2535301200456458802993406410752, 5070602400912917605986812821504, 10141204801825835211973625643008, 20282409603651670423947251286016, 40564819207303340847894502572032, 81129638414606681695789005144064, 162259276829213363391578010288128, 324518553658426726783156020576256, 649037107316853453566312041152512, 1298074214633706907132624082305024, 2596148429267413814265248164610048, 5192296858534827628530496329220096, 10384593717069655257060992658440192, 20769187434139310514121985316880384, 41538374868278621028243970633760768, 83076749736557242056487941267521536, 166153499473114484112975882535043072, 332306998946228968225951765070086144, 664613997892457936451903530140172288, 1329227995784915872903807060280344576, 2658455991569831745807614120560689152, 5316911983139663491615228241121378304, 10633823966279326983230456482242756608, 21267647932558653966460912964485513216, 42535295865117307932921825928971026432, 85070591730234615865843651857942052864, 170141183460469231731687303715884105728, f192(0, 0, 1), f192(0, 0, 2), f192(0, 0, 4)]


def level(n0, n1, bit):
    # One level of a fixed-depth Merkle tree. The node is the right child when bit is 1.
    s = StackBuf(2)
    hint_witness(s, "path_element")
    m0 = bit * (n0 + s[0])
    m1 = bit * (n1 + s[1])
    left = [n0 + m0, n1 + m1]
    right = [s[0] + m0, s[1] + m1]
    h = StackBuf(13)
    sha3(left, right, h, tail=[1, 0, 0, 0], final=0)
    return h[0], h[1]


def main():
    token = StackBuf(2)
    hint_witness(token, "token")
    spending_key = StackBuf(2)
    hint_witness(spending_key, "spending_key")
    nullifying_key = StackBuf(2)
    hint_witness(nullifying_key, "nullifying_key")
    bound_params_hash = StackBuf(2)
    hint_witness(bound_params_hash, "bound_params_hash")

    # In place of the signature check: the prover knows the key behind the public key. Then step 4.
    public_key = StackBuf(13)
    sha3(spending_key, [1, 0], public_key, final=0)
    master_public_key = StackBuf(13)
    sha3(public_key[0:2], nullifying_key, master_public_key, tail=[1, 0, 0, 0], final=0)

    # Input 0. The bits of its leaf index, each 0 or 1.
    index_0 = StackBuf(16)
    hint_witness(index_0, "leaf_index_bits")
    index_0_lane = 0
    for k in unroll(0, 16):
        b = index_0[k]
        index_0[k] = b * b
        index_0_lane += b * INDEX_WEIGHT[k]
    # Step 3. The nullifier of the note's position: the index as a word.
    nullifier_0 = StackBuf(13)
    sha3(nullifying_key, [0, Y * index_0_lane], nullifier_0, tail=[1, 0, 0, 0], final=0)
    # Step 5. The note public key, the commitment and its Merkle path.
    random_0 = StackBuf(2)
    hint_witness(random_0, "random")
    value_in_0_high = hint_witness("input_value_high")
    assert value_in_0_high == 0
    value_in_0 = hint_witness("input_value")
    value_in_0_bits = StackBuf(128)
    hint_decompose_bits(value_in_0_bits, value_in_0, 128)
    value_in_0_acc = 0
    for k in unroll(0, 128):
        b = value_in_0_bits[CIDX[k]]
        value_in_0_bits[CIDX[k]] = b * b
        value_in_0_acc += b * WEIGHT[k]
    assert value_in_0_acc == value_in_0
    npk_0 = StackBuf(13)
    sha3(master_public_key[0:2], random_0, npk_0, tail=[1, 0, 0, 0], final=0)
    commitment_0 = StackBuf(13)
    sha3(npk_0[0:2], token, commitment_0, tail=[value_in_0_high, value_in_0, 1, 0], final=0)
    root_0_0 = commitment_0[0]
    root_0_1 = commitment_0[1]
    for l in unroll(0, 16):
        root_0_0, root_0_1 = level(root_0_0, root_0_1, index_0[l])

    # Input 1. The bits of its leaf index, each 0 or 1.
    index_1 = StackBuf(16)
    hint_witness(index_1, "leaf_index_bits")
    index_1_lane = 0
    for k in unroll(0, 16):
        b = index_1[k]
        index_1[k] = b * b
        index_1_lane += b * INDEX_WEIGHT[k]
    # Step 3. The nullifier of the note's position: the index as a word.
    nullifier_1 = StackBuf(13)
    sha3(nullifying_key, [0, Y * index_1_lane], nullifier_1, tail=[1, 0, 0, 0], final=0)
    # Step 5. The note public key, the commitment and its Merkle path.
    random_1 = StackBuf(2)
    hint_witness(random_1, "random")
    value_in_1_high = hint_witness("input_value_high")
    assert value_in_1_high == 0
    value_in_1 = hint_witness("input_value")
    value_in_1_bits = StackBuf(128)
    hint_decompose_bits(value_in_1_bits, value_in_1, 128)
    value_in_1_acc = 0
    for k in unroll(0, 128):
        b = value_in_1_bits[CIDX[k]]
        value_in_1_bits[CIDX[k]] = b * b
        value_in_1_acc += b * WEIGHT[k]
    assert value_in_1_acc == value_in_1
    npk_1 = StackBuf(13)
    sha3(master_public_key[0:2], random_1, npk_1, tail=[1, 0, 0, 0], final=0)
    commitment_1 = StackBuf(13)
    sha3(npk_1[0:2], token, commitment_1, tail=[value_in_1_high, value_in_1, 1, 0], final=0)
    root_1_0 = commitment_1[0]
    root_1_1 = commitment_1[1]
    for l in unroll(0, 16):
        root_1_0, root_1_1 = level(root_1_0, root_1_1, index_1[l])
    # Every input's path reaches the first input's root.
    assert root_1_0 == root_0_0
    assert root_1_1 == root_0_1
    sum_in_1 = StackBuf(129)
    sum_in_1_carry = 0
    for k in unroll(0, 128):
        p = value_in_0_bits[CIDX[k]]
        q = value_in_1_bits[CIDX[k]]
        t = p + q
        sum_in_1[k] = t + sum_in_1_carry
        sum_in_1_carry = q + t * (q + sum_in_1_carry)
    sum_in_1[128] = sum_in_1_carry

    # Output 0. Step 6: its value is below 2^120. Step 7: its commitment.
    npk_out_0 = StackBuf(2)
    hint_witness(npk_out_0, "output_npk")
    value_out_0 = hint_witness("output_value")
    value_out_0_bits = StackBuf(128)
    hint_decompose_bits(value_out_0_bits, value_out_0, 128)
    value_out_0_acc = 0
    for k in unroll(0, 120):
        b = value_out_0_bits[CIDX[k]]
        value_out_0_bits[CIDX[k]] = b * b
        value_out_0_acc += b * WEIGHT[k]
    assert value_out_0_acc == value_out_0
    commitment_out_0 = StackBuf(13)
    sha3(npk_out_0, token, commitment_out_0, tail=[0, value_out_0, 1, 0], final=0)

    # Output 1. Step 6: its value is below 2^120. Step 7: its commitment.
    npk_out_1 = StackBuf(2)
    hint_witness(npk_out_1, "output_npk")
    value_out_1 = hint_witness("output_value")
    value_out_1_bits = StackBuf(128)
    hint_decompose_bits(value_out_1_bits, value_out_1, 128)
    value_out_1_acc = 0
    for k in unroll(0, 120):
        b = value_out_1_bits[CIDX[k]]
        value_out_1_bits[CIDX[k]] = b * b
        value_out_1_acc += b * WEIGHT[k]
    assert value_out_1_acc == value_out_1
    commitment_out_1 = StackBuf(13)
    sha3(npk_out_1, token, commitment_out_1, tail=[0, value_out_1, 1, 0], final=0)
    sum_out_1 = StackBuf(121)
    sum_out_1_carry = 0
    for k in unroll(0, 120):
        p = value_out_0_bits[CIDX[k]]
        q = value_out_1_bits[CIDX[k]]
        t = p + q
        sum_out_1[k] = t + sum_out_1_carry
        sum_out_1_carry = q + t * (q + sum_out_1_carry)
    sum_out_1[120] = sum_out_1_carry

    # Step 8. The balance, over the integers.
    total_in = 0
    for k in unroll(0, 129):
        total_in += sum_in_1[k] * PACK[k]
    total_out = 0
    for k in unroll(0, 121):
        total_out += sum_out_1[k] * PACK[k]
    assert total_in == total_out

    # Step 1. y, the Keccak-256 of the 6 public signals and the flag byte: 193 bytes, two blocks.
    # The first block is the first four words and the first lane of the fifth. It is not the last block, so
    # lane 16 also holds END_BIT for the instruction to cancel. Each later word is split into its four lanes:
    # a cell is lo + Y * hi with both parts in K.
    w4_0 = StackBuf(1)
    hint_f192_limbs(w4_0, commitment_out_0[0])
    w4_1 = (commitment_out_0[0] + w4_0[0]) * Y_INV
    assert_in_k(w4_0[0], w4_1)
    w4_2 = StackBuf(1)
    hint_f192_limbs(w4_2, commitment_out_0[1])
    w4_3 = (commitment_out_0[1] + w4_2[0]) * Y_INV
    assert_in_k(w4_2[0], w4_3)
    w5_0 = StackBuf(1)
    hint_f192_limbs(w5_0, commitment_out_1[0])
    w5_1 = (commitment_out_1[0] + w5_0[0]) * Y_INV
    assert_in_k(w5_0[0], w5_1)
    w5_2 = StackBuf(1)
    hint_f192_limbs(w5_2, commitment_out_1[1])
    w5_3 = (commitment_out_1[1] + w5_2[0]) * Y_INV
    assert_in_k(w5_2[0], w5_3)
    block = StackBuf(13)
    block[0] = root_0_0
    block[1] = root_0_1
    block[2] = bound_params_hash[0]
    block[3] = bound_params_hash[1]
    block[4] = nullifier_0[0]
    block[5] = nullifier_0[1]
    block[6] = nullifier_1[0]
    block[7] = nullifier_1[1]
    block[8] = w4_0[0] + END_BIT
    for j in unroll(9, 13):
        block[j] = 0
    absorbed = StackBuf(13)
    sha3([0, 0], [0, 0], absorbed, state=block, final=0)
    # The second block: the remaining lanes, then the flag byte 0x00 and Keccak's padding byte 0x01.
    rest = StackBuf(8)
    rest[0] = w4_1 + Y * w4_2[0]
    rest[1] = w4_3 + Y * w5_0[0]
    rest[2] = w5_1 + Y * w5_2[0]
    rest[3] = w5_3 + FLAG_AND_PAD
    rest[4] = 0
    rest[5] = 0
    rest[6] = 0
    rest[7] = 0
    digest = StackBuf(13)
    sha3(rest[0:2], rest[2:4], digest, state=absorbed, tail=rest[4:8], final=0)

    # 21 permutations of a constant, read by nothing: the hash table then has 65 rows.
    for j in unroll(0, 21):
        unused = StackBuf(13)
        sha3([0, 0], [0, 0], unused, final=0)

    # The public input is y.
    p = GEN ** 0
    p[1] = digest[0]
    p[GEN] = digest[1]
    return
