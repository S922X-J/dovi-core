# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic checks for docs/parser-framing-history-contract.md (c54.10).

Not a decoder, vendor execution, independent format oracle, or reachability proof.
No artifacts required. Unsafe counts are numbers only; never perform their copies.
"""

import unittest


def trim_counts(source):
    """Model small-length scans; reject physical underreads, never copy."""
    if len(source) > 1023:
        raise ValueError("outside modeled rc1 length range")
    outer = len(source)
    for _ in range(63):
        if outer <= 0:
            raise IndexError("outer scan before source")
        if source[outer - 1]:
            break
        outer -= 1
    inner = outer - 5
    if inner > 0:
        while True:
            index = 5 + inner - 1
            if not 0 <= index < len(source):
                raise IndexError("inner scan outside source")
            if source[index]:
                break
            inner -= 1
    return outer, inner


def signed32(value):
    return ((value + (1 << 31)) % (1 << 32)) - (1 << 31)


class ParserFramingHistoryTests(unittest.TestCase):
    def test_two_scans_and_outer_63_byte_cap(self):  # F1
        for zeros, outer in ((0, 100), (1, 99), (62, 38), (63, 37), (64, 37)):
            with self.subTest(zeros=zeros):
                self.assertEqual(trim_counts(bytes([1]) * (100 - zeros) + bytes(zeros)),
                                 (outer, 95 - zeros))

    def test_caller_negative_post_trim_count(self):  # F2
        record = bytes([0, 1]) + bytes(96)
        self.assertEqual(trim_counts(bytes(3) + record[1:]), (37, -1))

    def test_signed_overflow_is_explicit(self):  # O2
        self.assertEqual(signed32(0xFFFFFFFF), -1)
        self.assertEqual(signed32(0x80000000), -(1 << 31))
        self.assertEqual(signed32(1 << 32), 0)

    def test_short_zero_inputs_stop_before_python_negative_indexing(self):  # F2
        for size in range(7):
            with self.subTest(size=size), self.assertRaises(IndexError):
                trim_counts(bytes(size))
        with self.assertRaises(IndexError):
            trim_counts(bytes(100))
        with self.assertRaises(ValueError):
            trim_counts(bytes(1024))
        self.assertEqual(trim_counts(b"\x00\x00\x01"), (3, -2))

    def test_sufficient_local_predicate_for_every_last_nonzero_position(self):  # F1
        # Single nonzero is worst case for backwards scans; earlier bytes cannot
        # lengthen either scan. Covers every length and last-nonzero location.
        for n in range(7, 1024):
            for last in range(5, n):
                source = bytes(last) + b"\x01" + bytes(n - last - 1)
                outer, copied = trim_counts(source)
                self.assertGreaterEqual(outer, 6)
                self.assertEqual(copied, last - 4)
                self.assertLessEqual(copied, 1018)

    def test_start_code_shape_does_not_prove_payload(self):  # F3
        source = b"\x00\x00\x00\x01\x19" + bytes(95)
        self.assertEqual(trim_counts(source), (37, 0))
        self.assertFalse(any(source[5:]))
        # Two arbitrary nonzero payload bytes pass local predicate, not grammar.
        self.assertEqual(trim_counts(source[:5] + b"xx"), (7, 2))

    def test_hevc_clamp_and_av1_record_local_extents(self):  # F4
        self.assertEqual([min(size, 1021) + 2 for size in (1, 5, 1021, 1022)],
                         [3, 7, 1023, 1023])
        for length, header in ((0, 12), (255, 12), (256, 13), (511, 13)):
            self.assertLessEqual(length + 5, 516)
            required = header + length
            declared = header
            auxiliary_remaining = required + 8
            if length:
                self.assertLess(declared, required)
                self.assertLessEqual(required, auxiliary_remaining)
                # Existing whole-auxiliary check can pass despite short record.

    def test_serializer_envelope_and_signed_counterexample(self):  # O1/O2
        self.assertEqual(71 + 255 * 261, 66626)
        self.assertEqual(71 + 254 * 261, 66365)
        for count in range(256):
            for length in range(257):
                serialized = 71 + count * (5 + length)
                self.assertTrue(71 <= serialized <= 66626)
        candidate = signed32(71 + 5 + 0xFFFFFFB3)
        self.assertEqual(candidate, -1)
        self.assertLessEqual(candidate, 66626)
        self.assertLessEqual(0, signed32(1024 - candidate))
        self.assertEqual(candidate & ((1 << 64) - 1), (1 << 64) - 1)
        self.assertGreater(0, signed32(1024 - (-(1 << 31))))
        # No enormous serializer loop/copy performed; reachability unproved.

    def test_metadata_copy_and_caller_have_different_limits(self):  # O3
        for length, copied, accepted in ((1023, True, True), (1024, True, False),
                                        (1025, False, False)):
            self.assertEqual(0 <= 1024 - length, copied)
            self.assertEqual(length < 1024, accepted)
        # Possible bounded serializer size arithmetic, not accepted RPU fixtures.
        for final_length, total in ((164, 1023), (165, 1024), (166, 1025)):
            self.assertEqual(71 + 3 * 261 + 5 + final_length, total)

    def test_composer_limit_and_single_slot_history(self):  # O4
        count = 0
        for _ in range(5):
            if count < 6393:
                count += 1800
        self.assertEqual(count, 7200)
        self.assertEqual(6392 + 1800, 8192)
        # Ordinary-only drain consumes sole length regardless of decoder result.
        for decoder_result in (17, -3, 0, -20, -21):
            queued = 4
            events = []
            while queued:
                queued = 0
                if decoder_result > 0:
                    events.append(0)
                elif decoder_result not in (-20, -21):
                    events.append(1)
            self.assertLessEqual(len(events), 1)

    def test_callback_metadata_failure_is_composer_only(self):  # O5
        composer, metadata, process_status = 0, 0, 0
        composer += 1800  # Composer validation succeeded before metadata failed.
        self.assertEqual((composer, metadata, process_status), (1800, 0, 0))
        self.assertTrue(composer < 8196 and metadata < 1024)
        # Driver therefore cannot infer coherent output pair from status alone.

    def test_eos_true_false_reset_is_not_fresh(self):  # H1
        backing = b"\x00\x00\x00\x01\x19\x00\x00"
        self.assertEqual(trim_counts(backing[:5]), (5, 0))
        # Declared length 4 rejects before copy; logger still needs backing[5:7].
        rejected = b"\x00\x00\x00\x01\xaa\xbb\xcc"
        self.assertEqual(trim_counts(rejected[:4]), (4, -1))
        self.assertEqual(rejected[5:7], b"\xbb\xcc")
        eos = 0
        terminals = []
        for operation in ("false", "true", "false", "reset", "false"):
            if operation == "true":
                eos = 1
            terminals.append(-21 if eos else -20)
        self.assertEqual(terminals, [-20, -21, -21, -21, -21])

    def test_reset_footprint_preserves_cache_and_clears_payload(self):  # H2/H3
        decoder = bytearray([0xA5]) * 0x5186A
        for start, end in ((0x20, 0x28), (0x326E8, 0x326EC),
                           (0x316E0, 0x316E1), (0x32F80, 0x330B6),
                           (0x330B6, 0x437FA), (0x437FA, 0x5186A)):
            decoder[start:end] = bytes(end - start)
        decoder[0x315D4:0x315D8] = (4).to_bytes(4, "little")
        decoder[0x38:0x3C] = (1).to_bytes(4, "little")
        for start, end in ((0x28, 0x2C), (0x64, 0x80),
                           (0x315D8, 0x316D8), (0x316E8, 0x326E8)):
            self.assertEqual(decoder[start:end], bytes([0xA5]) * (end - start))
        self.assertEqual(0x437FA - 0x330B6, 67396)
        self.assertEqual(decoder[0x437FA:], bytes(0xE070))
        self.assertEqual(decoder[0x32F80 + 0x1B], 0)
        self.assertNotEqual(decoder[0x7C], 0)  # Stale eligibility, cleared content.

    def test_shorter_push_leaves_previous_suffix(self):  # H3
        slot = bytearray(4096)
        slot[:8] = b"abcdefgh"
        slot[:4] = b"WXYZ"
        self.assertEqual(slot[:8], b"WXYZefgh")
        length = 4
        self.assertLessEqual(length + 5, len(slot))
        self.assertNotEqual(slot[length:length + 4], bytes(4))

    def test_allocation_end_and_normal_failure_unwind(self):  # A1
        self.assertEqual(0x770 + 0x10442 + 0x518DA, 402572)
        self.assertEqual(0x70 + 0x437FA + 0xE070, 0x518DA)
        for owned, freed in (((), ()), (("context",), ("context",)),
                             (("context", "scratch"), ("scratch", "context")),
                             (("context", "scratch", "arena"),
                              ("scratch", "arena", "context"))):
            self.assertEqual(set(owned), set(freed))
            self.assertEqual(len(freed), len(set(freed)))
            self.assertNotIn("borrowed_input", freed)


if __name__ == "__main__":
    unittest.main()
