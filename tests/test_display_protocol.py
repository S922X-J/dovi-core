# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Finite source translations for docs/display-static-protocol.md (c54.19.1).

NOT extracted C execution, hardware simulation, reachability or memory-model proof.
One valid registered, enabled, unlocked channel; current VSYNC mode 1; no auto-start,
manual/debug mode, conflicts on writes, or simultaneous callers. Pending callback
is an explicit premise. Tokens label intent only, not source-carried generations.
The separate release predicate is a REQUIRED contract with external proof inputs,
not recovered vendor behavior. No private artifacts, binaries or devices needed.
"""

import itertools
import unittest


class Rdma:
    def __init__(self, read_channel=False):
        self.read_channel = read_channel
        self.manager_enabled = True
        self.desired = self.current = 1
        self.pending = []
        self.table = ()
        self.trigger = False
        self.software_done = False
        self.mmio_requests = []

    def stop(self):  # RM:750-758; trigger denotes requested state, not hardware ack.
        self.trigger = False

    def clear(self):  # RM:1089-1119
        self.stop()
        self.pending.clear()

    def config(self, trigger=True):  # RM:792-793,830-883,1067-1076
        if not self.manager_enabled:
            return 0
        self.trigger = bool(trigger and self.pending)
        if self.trigger:
            self.table = tuple(self.pending)
        if not self.read_channel:
            self.pending.clear()
        return int(self.trigger)

    def callback(self):  # R:516-547,666-688; manager clears IRQ only afterwards.
        self.config(self.current == 1)
        self.software_done = True

    def write(self, value, capacity=2):  # RM:1397-1420, scaled to two entries.
        if len(self.pending) >= capacity:
            self.mmio_requests.extend(self.pending)
            self.pending.clear()
        self.pending.append(value)


def shadow_read(hardware, conflict=None, pending=None, mirror=None):
    # RM reads hardware first even when software storage supplies returned value.
    value = hardware if conflict is None else conflict
    if conflict is None and pending is not None:
        return pending
    return value if mirror is None else mirror


def fuchsia_stop(samples, expected):
    # FE:386-400; samples are synthetic, no clock, MMIO or S922X-J applicability.
    matched = any(done == expected for done in samples[:5])
    return matched, True  # Table-ready assignment follows even on exhaustion.


def may_release(generation, proofs, uncertain=False):
    # Required contract only: every input must come from an external owner oracle.
    return (generation is not None and not uncertain
            and all(proofs.get(name) == generation for name in PROOFS))


PROOFS = (
    "admission_closed", "callbacks_joined", "no_future_rearm", "software_borrows",
    "rdma_last_read", "bl_header_body_pages", "el_header_body_pages",
    "composer_settings_lut", "osd_afbc_and_downstream", "vpp_venc_output",
)


class DisplayProtocolTests(unittest.TestCase):
    def test_stop_pending_callback_rearms(self):  # S1: RM:750-758; R:516-547
        m = Rdma()
        m.pending = ["B"]
        m.trigger = True
        m.stop()
        self.assertFalse(m.trigger)
        self.assertEqual(m.pending, ["B"])
        m.callback()
        self.assertTrue(m.trigger)
        self.assertEqual(m.table, ("B",))
        self.assertTrue(m.software_done)

    def test_clear_without_producer_stays_stopped(self):  # RM:1089-1119,830-859
        m = Rdma()
        m.pending = ["B"]
        m.trigger = True
        m.clear()
        m.callback()
        self.assertEqual(m.pending, [])
        self.assertFalse(m.trigger)
        self.assertTrue(m.software_done)  # Callback receipt, not table execution.

    def test_clear_producer_callback_rearms(self):  # S2: RM:1349-1431
        m = Rdma()
        m.pending = ["old"]
        m.clear()
        m.write("B")
        m.callback()
        self.assertEqual(m.table, ("B",))
        self.assertTrue(m.trigger)

    def test_desired_disable_not_current_disable(self):  # S3: R:427-430,1063-1077
        m = Rdma()
        m.pending = ["B"]
        m.desired = 0
        m.callback()
        self.assertTrue(m.trigger)
        self.assertEqual(m.current, 1)
        m.current = m.desired  # Only end-of-config adoption modeled, not whole call.
        m.callback()
        self.assertFalse(m.trigger)

    def test_read_list_rearms_without_producer(self):  # S4: RM:1067-1076
        m = Rdma(read_channel=True)
        m.pending = ["status address"]
        self.assertEqual(m.config(), 1)
        m.stop()
        m.callback()
        self.assertTrue(m.trigger)
        self.assertEqual(m.pending, ["status address"])
        m.clear()
        m.callback()
        self.assertFalse(m.trigger)

    def test_manager_disable_bypasses_trigger_zero(self):  # S5: RM:792-793
        m = Rdma()
        m.trigger = True
        m.manager_enabled = False
        self.assertEqual(m.config(False), 0)
        self.assertTrue(m.trigger)
        m.stop()  # rdma_stop has no such enable gate.
        self.assertFalse(m.trigger)

    def test_overflow_requests_old_writes_then_queues_new(self):  # RM:1397-1420
        m = Rdma()
        for value in ("LUT[0]", "LUT[1]", "LUT[2]"):
            m.write(value)
        self.assertEqual(m.mmio_requests, ["LUT[0]", "LUT[1]"])
        self.assertEqual(m.pending, ["LUT[2]"])
        self.assertFalse(m.software_done)
        self.assertFalse(m.trigger)

    def test_all_shadow_hit_combinations(self):  # RM:1121-1201
        expected = ("H", "M", "P", "P", "C", "M", "C", "M")
        for flags, value in zip(itertools.product((False, True), repeat=3), expected):
            conflict, pending, mirror = flags
            self.assertEqual(shadow_read("H", "C" if conflict else None,
                                         "P" if pending else None,
                                         "M" if mirror else None), value)
        self.assertEqual(shadow_read(7, pending=0), 0)

    def test_intent_done_latch_and_retirement_are_distinct(self):
        m = Rdma()
        m.pending = ["B"]
        executed, latched, retired = {"A"}, set(), set()  # External premises.
        m.callback()  # Callback due to A arms B, then reports software done.
        self.assertEqual(m.table, ("B",))
        self.assertTrue(m.software_done)
        self.assertNotIn("B", executed)
        self.assertFalse(latched)
        self.assertFalse(retired)
        latched.add("B")  # Even external latch proof supplies no old last-read proof.
        self.assertNotIn("A", retired)

    def test_lost_completion_does_not_mean_no_execution(self):
        m = Rdma()
        m.pending = ["A"]
        m.config()
        executed = {"A"}  # External execution premise; callback never delivered.
        self.assertIn("A", executed)
        self.assertFalse(m.software_done)
        self.assertFalse(may_release("A", {}))

    def test_comparison_stop_exhaustion_still_releases_tables(self):  # FE:386-400
        self.assertEqual(fuchsia_stop([0] * 5, 2), (False, True))
        self.assertEqual(fuchsia_stop([0, 2, 0, 0, 0], 2), (True, True))
        # Equality, not subset: unrelated/stale done bits also prevent a match.
        self.assertEqual(fuchsia_stop([3] * 5, 2), (False, True))

    def test_required_release_needs_every_generation_bound_proof(self):
        complete = dict.fromkeys(PROOFS, "A")
        self.assertTrue(may_release("A", complete))
        for missing in PROOFS:
            for absent in (None, "B"):
                with self.subTest(missing=missing, absent=absent):
                    proofs = complete | {missing: absent}
                    self.assertFalse(may_release("A", proofs))
        self.assertFalse(may_release("A", complete, uncertain=True))

    def test_timeout_loss_and_partial_stop_retain_entire_resource_set(self):
        resources = {"BL header/body/page-map", "EL header/body/page-map",
                     "settings/LUT", "queue/mirror/read-list", "mappings/canvas",
                     "aux/parser/control borrows", "shared OSD/VPU/output"}
        for failure in ("timeout", "trace loss", "partial stop", "unknown secure reads"):
            with self.subTest(failure=failure):
                held = resources.copy()
                if may_release("A", dict.fromkeys(PROOFS, "A"), uncertain=True):
                    held.clear()
                self.assertEqual(held, resources)


if __name__ == "__main__":
    unittest.main()
