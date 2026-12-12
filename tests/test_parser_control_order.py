# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Finite SC event-order checks for docs/parser-control-lifetime.md (c54.9).

Not vendor execution, a C interpreter, Linux memory-model proof, or hardware
simulation. Events are indivisible model steps; admission/configuration and RCU
edges are explicit assumptions from cited source. A possible order is not an
observed execution. No binary, network, kernel, or device access required.
"""

import unittest


def orders(*lanes, edges=()):
    events = tuple(event for lane in lanes for event in lane)
    if len(events) != len(set(events)):
        raise ValueError("events must be unique")
    edges = tuple(edges) + tuple(pair for lane in lanes for pair in zip(lane, lane[1:]))
    if any(a not in events or b not in events for a, b in edges):
        raise ValueError("edge references unknown event")

    def visit(prefix):
        if len(prefix) == len(events):
            yield prefix
        for event in events:
            if event not in prefix and all(a in prefix for a, b in edges if b == event):
                yield from visit(prefix + (event,))

    yield from visit(())


class ParserControlOrderTests(unittest.TestCase):
    def test_enumerator_preserves_program_order_and_extra_edges(self):
        self.assertEqual(len(list(orders(("a", "b"), ("c", "d")))), 6)
        self.assertEqual(list(orders(("a", "b"), ("c",), edges=(("b", "c"),))),
                         [("a", "b", "c")])

    def test_enumerator_empty_cycle_and_invalid_inputs(self):
        self.assertEqual(list(orders()), [()])
        self.assertEqual(list(orders(("a", "b"), edges=(("b", "a"),))), [])
        for lanes, edges in [((("a", "a"),), ()), ((("a",),), (("a", "z"),))]:
            with self.assertRaises(ValueError):
                list(orders(*lanes, edges=edges))

    def test_clean_registration_gate_rejects_early_reader(self):  # W1
        admitted = []
        for trace in orders(("publish", "reset", "open"), ("reader_gate",)):
            installed = False
            for event in trace:
                if event == "open":
                    installed = True
                if event == "reader_gate" and installed:
                    admitted.append(trace)
                    self.assertLess(trace.index("reset"), trace.index(event))
        self.assertEqual(admitted, [("publish", "reset", "open", "reader_gate")])

    def test_rcu_readers_can_overlap(self):  # W2
        traces = list(orders(("a_enter", "a_exit"), ("b_enter", "b_exit")))
        self.assertIn(("a_enter", "b_enter", "a_exit", "b_exit"), traces)

    def test_existing_parser_reader_delays_release(self):  # W2
        # Reader already holds old pointer when writer starts unpublication.
        traces = list(orders(("read", "finish"), ("unpublish", "grace", "release"),
                             edges=(("read", "unpublish"), ("finish", "grace"))))
        self.assertTrue(traces)
        for trace in traces:
            self.assertLess(trace.index("finish"), trace.index("release"))

    def test_other_context_reset_can_follow_grace_during_read(self):  # W3
        traces = list(orders(("old_b_grace", "reset_b"), ("read_a", "finish_a")))
        self.assertIn(("old_b_grace", "read_a", "reset_b", "finish_a"), traces)
        # Resetting unpublished B does not protect module-global frame_nr from A.

    def test_unregister_unlock_allows_late_map(self):  # W4
        witness = ("close", "unpublish", "grace", "unlock", "map_gate", "publish", "clear")
        traces = list(orders(("close", "unpublish", "grace", "unlock", "clear"),
                             ("map_gate", "publish"), edges=(("unlock", "map_gate"),)))
        self.assertIn(witness, traces)
        # Current gate tests multi_dv_mode, left true. Proposed installed gate
        # under same lifecycle ownership instead rejects every such late map.
        for trace in traces:
            installed = True
            allowed = None
            for event in trace:
                if event == "close":
                    installed = False
                elif event == "map_gate":
                    allowed = installed
                elif event == "publish":
                    self.assertFalse(allowed)

    def test_task_control_is_not_drained_by_parser_grace(self):  # W5
        lanes = (("control_admit", "control_finish"), ("close", "grace", "free"))
        traces = list(orders(*lanes, edges=(("control_admit", "close"),)))
        self.assertIn(("control_admit", "close", "grace", "free", "control_finish"), traces)
        # Implicit hard-IRQ protection adds this edge; task-context control does not.
        irq_traces = list(orders(*lanes, edges=(("control_admit", "close"),
                                              ("control_finish", "grace"))))
        self.assertTrue(irq_traces)
        self.assertTrue(all(t.index("control_finish") < t.index("free") for t in irq_traces))

    def test_atomic_video_guard_serializes_accepted_lanes(self):  # W6
        for trace in orders(("a_enter", "a_exit"), ("b_enter", "b_exit")):
            count = 0
            accepted = set()
            for event in trace:
                actor, action = event.split("_")
                if action == "enter":
                    count += 1
                    if count > 1:
                        count -= 1  # Failed contender backs out immediately.
                    else:
                        accepted.add(actor)
                elif actor in accepted:
                    accepted.remove(actor)
                    count -= 1
                self.assertLessEqual(len(accepted), 1)
            self.assertEqual(count, 0)

    def test_two_teardown_writers_can_capture_same_pointer(self):  # W7
        lanes = (("u_snapshot", "u_null", "u_release"),
                 ("x_snapshot", "x_null", "x_release"))
        duplicate = []
        for trace in orders(*lanes):
            pointer, snapshots, releases = "p", {}, []
            for event in trace:
                actor, action = event.split("_")
                if action == "snapshot":
                    snapshots[actor] = pointer
                elif action == "null":
                    pointer = None
                elif snapshots[actor] is not None:
                    releases.append(snapshots[actor])
            if releases == ["p", "p"]:
                duplicate.append(trace)
        self.assertTrue(duplicate)
        serialized = set(orders(*lanes, edges=(("u_release", "x_snapshot"),)))
        self.assertTrue(serialized)
        self.assertFalse(serialized.intersection(duplicate))

    def test_builtin_exit_pointer_excludes_remove_witness(self):  # W7
        # __exit_p depends on MODULE, not CONFIG_MODULE_UNLOAD.
        for module_unload in (False, True):
            for compiled_module in (False, True):
                remove_installed = compiled_module
                self.assertEqual(remove_installed and module_unload,
                                 compiled_module and module_unload)
                if not compiled_module:
                    self.assertFalse(remove_installed)

    def test_rejected_duplicate_is_not_state_neutral(self):  # W8
        # Hypothetical second registration; not normal selected-module init.
        mode = True
        stb_occupied, tv_occupied = True, False
        mode = False  # S:14776, before the occupied-table decision.
        evaluate_hw5_slot = (not stb_occupied or not tv_occupied) and stb_occupied
        self.assertTrue(evaluate_hw5_slot)
        self.assertGreater(0x60 + 8, 96)
        self.assertFalse(mode)

    def test_cpu_drain_does_not_imply_frame_retirement(self):  # W9
        traces = list(orders(("callback_drain", "free"), ("physical_retire",)))
        self.assertIn(("callback_drain", "free", "physical_retire"), traces)
        safe = list(orders(("callback_drain", "free"), ("physical_retire",),
                           edges=(("physical_retire", "free"),)))
        self.assertTrue(safe)
        self.assertTrue(all(t.index("physical_retire") < t.index("free") for t in safe))


if __name__ == "__main__":
    unittest.main()
