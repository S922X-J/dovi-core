# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic proposed contract checks, NOT vendor code or a hardware simulator.

Traceability: docs/vdin-lifecycle-contract.md INV-1–8; source gaps P1–P5
remain open. Every producer/idle/frame-access proof below is a trusted EXTERNAL
ORACLE ASSUMPTION, not an implementation, register observation or timeout.

Bounds: one controller, one epoch at a time, two sequential epochs/checkouts,
two outstanding submissions/frames, one callback and up to two loans in witnesses.
Explore all 24
orders of stop/admit/finish/producer acknowledgment and all 120 orders of five
independent drain events, attempting release after each event. These serialized
steps assume the contract's atomic boundary; no kernel scheduling, memory model,
DMA/cache/fence semantics, real allocator or functioning quarantine is tested.
Resource tokens stand for distinct backing/core-import/interface-get/UVM-handle
obligations, not concrete reference implementations. Cancellation is settlement,
not evidence of idle. Quarantine retains resources even after late debt retirement;
recorded frame returns retire debt, never publish writable storage or reopen gates.
One stop attempt per epoch; no re-exposure after STOPPING. Oracle acknowledgments
are assumed stable for that attempt. Suspend has no modeled resume operation.
"""

import copy
import itertools
import unittest


class Lifecycle:
    KINDS = ("backing", "core-import", "interface-get", "uvm-handle")

    def __init__(self):
        self.state = "EMPTY"
        self.owner = None
        self.epoch = 0
        self.serial = 0
        self.resources = []
        self.released = []
        self.pending = set()
        self.callbacks = set()
        self.frames = {}
        self.loans = {}
        self.returns = []
        self.admission_closed = True
        self.exposed = False
        self.producer = self.idle = None
        self.quarantined = False
        self.ban = None

    @staticmethod
    def require(condition):
        if not condition:
            raise ValueError("contract violation")

    def control(self, actor):
        self.require(self.owner is None or actor == self.owner)

    def token(self, kind):
        self.serial += 1
        return (kind, self.epoch, self.serial)

    def prepare(self, actor="owner", resources=None):
        self.control(actor)
        self.require(self.state == "EMPTY" and not self.ban)
        kinds = self.KINDS if resources is None else resources
        self.require(tuple(kinds) == self.KINDS[:len(kinds)])
        self.owner = actor
        self.epoch += 1
        self.resources = [self.token(kind) for kind in kinds]
        self.exposed = False
        self.producer = self.idle = None
        self.state = "PREPARED"
        return True

    def start(self, actor="owner", failed=False):
        self.control(actor)
        self.require(self.state == "PREPARED" and not self.ban)
        self.require(len(self.resources) == len(self.KINDS))
        # Exposure precedes even a failed activation attempt (S7).
        self.exposed = True
        self.producer = self.idle = None
        self.admission_closed = False
        self.state = "RUNNING"
        if failed:
            self.stop(actor)
        return not failed

    def stop(self, actor="owner", ban=None):
        self.control(actor)
        self.require(ban in (None, "suspend", "remove"))
        if ban:
            self.ban = ban
        if self.state in ("EMPTY", "STOPPING", "QUARANTINED"):
            return
        self.admission_closed = True
        self.state = "STOPPING"
        if not self.exposed:
            # Synthetic audited no-publication premise, never inferred from error.
            self.producer = self.idle = True

    def close(self, actor="owner"):
        self.stop(actor)

    def qbuf(self, actor="owner", accepted=True):
        self.control(actor)
        self.require(self.state == "RUNNING" and not self.admission_closed)
        # Atomic rollback abstracts acquisition + put of fresh temporary gets.
        self.require(accepted)
        token = self.token("frame")
        self.pending.add(token)
        return token

    def admit(self, token):
        self.require(self.state == "RUNNING" and not self.admission_closed)
        self.require(token in self.pending)
        self.pending.remove(token)
        self.callbacks.add(token)

    def finish(self, token):
        self.require(token in self.callbacks)
        self.callbacks.remove(token)
        self.frames[token] = False

    def cancel(self, token):
        self.require(self.state in ("STOPPING", "QUARANTINED"))
        self.require(token in self.pending)
        self.pending.remove(token)

    def borrow(self, frame):
        self.require(self.state == "RUNNING" and not self.admission_closed)
        self.require(frame in self.frames)
        loan = self.token("loan")
        self.loans[loan] = frame
        return loan

    def retire(self, loan):
        self.require(loan in self.loans)
        del self.loans[loan]

    def prove_frame(self, frame):
        self.require(frame in self.frames)
        self.frames[frame] = True

    def return_frame(self, frame):
        self.require(self.frames.get(frame) is True)
        self.require(frame not in self.loans.values())
        del self.frames[frame]
        self.returns.append(frame)

    def prove(self, barrier, epoch):
        self.require(self.state in ("STOPPING", "QUARANTINED"))
        self.require(epoch == self.epoch and barrier in ("producer", "idle"))
        # Trusted oracle covers this owner/epoch/allocation set; no hardware claim.
        setattr(self, barrier, True)

    def quarantine(self, reason):
        self.require(self.state != "EMPTY")
        self.require(reason in ("timeout", "unknown-idle", "unknown-owner", "shared-service"))
        self.admission_closed = True
        self.quarantined = True
        self.state = "QUARANTINED"

    def release_guards(self):
        return {
            "admission": self.admission_closed is True,
            "producer": self.producer is True,
            "callbacks": not self.callbacks,
            "idle": self.idle is True,
            "consumers": not self.loans,
            "ledger": not self.pending and not self.frames,
            "not_quarantined": not self.quarantined,
        }

    def release(self):
        self.require(self.state in ("STOPPING", "QUARANTINED"))
        self.require(all(self.release_guards().values()))
        self.released.extend(reversed(self.resources))
        self.resources.clear()
        self.owner = None
        self.state = "EMPTY"


class LifecycleTests(unittest.TestCase):
    def prepared(self, resources=None):
        model = Lifecycle()
        self.assertTrue(model.prepare(resources=resources))
        return model

    def running(self):
        model = self.prepared()
        self.assertTrue(model.start())
        return model

    def rejected(self, model, method, *args, **kwargs):
        before = copy.deepcopy(vars(model))
        with self.assertRaises(ValueError):
            getattr(model, method)(*args, **kwargs)
        self.assertEqual(vars(model), before, method)

    def drained(self):
        model = self.running()
        model.stop()
        model.prove("producer", model.epoch)
        model.prove("idle", model.epoch)
        return model

    def frame(self, model):
        token = model.qbuf()
        model.admit(token)
        model.finish(token)
        return token

    def test_inv1_exclusive_owner_and_close_retention(self):  # Tests INV-1
        model = self.running()
        for method in ("prepare", "start", "stop", "close", "qbuf"):
            self.rejected(model, method, actor="other")
        owner, resources = model.owner, model.resources.copy()
        model.close()
        self.assertEqual(model.state, "STOPPING")
        self.assertEqual((model.owner, model.resources), (owner, resources))
        before = copy.deepcopy(vars(model))
        model.stop()
        self.assertEqual(vars(model), before)
        model.prove("producer", model.epoch)
        model.prove("idle", model.epoch)
        model.release()
        self.assertEqual(model.state, "EMPTY")
        self.assertIsNone(model.owner)

    def test_inv2_failed_qbuf_preserves_prior_checkout_and_loans(self):  # Tests INV-2
        model = self.running()
        frame = self.frame(model)
        loan = model.borrow(frame)
        self.rejected(model, "qbuf", accepted=False)
        self.assertIn(loan, model.loans)
        self.assertIn(frame, model.frames)
        self.assertEqual(len(model.resources), 4)
        model.retire(loan)
        model.prove_frame(frame)
        model.return_frame(frame)

    def test_inv3_exact_settlement_return_and_typed_put(self):  # Tests INV-3
        model = self.running()
        token = model.qbuf()
        model.admit(token)
        self.rejected(model, "admit", token)
        model.finish(token)
        self.rejected(model, "finish", token)
        loan1, loan2 = model.borrow(token), model.borrow(token)
        model.prove_frame(token)
        self.rejected(model, "return_frame", token)
        model.retire(loan1)
        self.rejected(model, "retire", loan1)
        self.rejected(model, "return_frame", token)
        model.retire(loan2)
        model.return_frame(token)
        self.rejected(model, "return_frame", token)
        self.rejected(model, "retire", ("core-import", model.epoch, 1))
        pending = model.qbuf()
        model.stop()
        model.cancel(pending)
        self.rejected(model, "cancel", pending)
        model.prove("producer", model.epoch)
        model.prove("idle", model.epoch)
        acquired = model.resources.copy()
        model.release()
        self.assertEqual(model.released, list(reversed(acquired)))
        self.assertEqual(len(set(model.released)), len(acquired))

    def test_inv4_epoch_and_checkout_serial_reject_stale_events(self):  # Tests INV-4
        model = self.running()
        old = self.frame(model)
        model.prove_frame(old)
        model.return_frame(old)
        current = self.frame(model)
        self.assertEqual(old[1], current[1])
        self.assertNotEqual(old[2], current[2])
        self.rejected(model, "return_frame", old)
        self.rejected(model, "prove_frame", old)
        model.prove_frame(current)
        model.return_frame(current)
        model.stop()
        epoch = model.epoch
        model.prove("producer", epoch)
        model.prove("idle", epoch)
        model.release()
        model.prepare()
        model.start()
        new = self.frame(model)
        self.assertGreater(new[1], old[1])
        model.stop()
        for method, args in (("prove", ("idle", epoch)),
                             ("prove", ("producer", epoch)),
                             ("finish", (old,)), ("retire", (old,)),
                             ("return_frame", (old,))):
            self.rejected(model, method, *args)
        self.assertIn(new, model.frames)

    def test_inv4_stale_completion_preserves_live_callback(self):  # Tests INV-4
        for next_epoch in (False, True):
            with self.subTest(next_epoch=next_epoch):
                model = self.running()
                old = self.frame(model)
                model.prove_frame(old)
                model.return_frame(old)
                if next_epoch:
                    model.stop()
                    model.prove("producer", model.epoch)
                    model.prove("idle", model.epoch)
                    model.release()
                    model.prepare()
                    model.start()
                current = model.qbuf()
                model.admit(current)
                self.rejected(model, "finish", old)
                self.assertIn(current, model.callbacks)
                model.finish(current)
                self.assertIn(current, model.frames)

    def test_inv5_admitted_completion_survives_list_removal(self):  # Tests INV-5
        model = self.running()
        token = model.qbuf()
        model.admit(token)
        self.assertNotIn(token, model.pending)
        self.assertIn(token, model.callbacks)
        model.stop()
        for method, args in (("qbuf", ()), ("admit", (token,)), ("start", ())):
            self.rejected(model, method, *args)
        model.prove("producer", model.epoch)
        model.prove("idle", model.epoch)
        self.rejected(model, "release")
        model.finish(token)
        self.rejected(model, "borrow", token)
        model.prove_frame(token)
        model.return_frame(token)
        model.release()
        self.rejected(model, "finish", token)

    def test_inv5_stop_denies_pending_completion(self):  # Tests INV-5
        model = self.running()
        token = model.qbuf()
        model.stop()
        self.rejected(model, "admit", token)
        model.cancel(token)
        model.prove("producer", model.epoch)
        model.prove("idle", model.epoch)
        model.release()
        self.assertEqual(model.state, "EMPTY")

    def test_inv6_per_frame_access_is_separate_proof(self):  # Tests INV-6
        model = self.running()
        frame = self.frame(model)
        self.rejected(model, "return_frame", frame)
        model.prove_frame(frame)
        model.return_frame(frame)
        self.rejected(model, "release")

    def test_inv6_each_release_conjunct_and_omission_control(self):  # Tests INV-6
        # Corrupt one internal condition at a time to isolate each R conjunct.
        # Each mutant omits that guard; independent retention assertion catches it.
        for gate in ("admission", "producer", "callbacks", "idle", "consumers",
                     "ledger", "not_quarantined"):
            for absent in (False, None):
                with self.subTest(gate=gate, absent=absent):
                    model = self.drained()
                    token = ("frame", model.epoch, 99)
                    if gate == "admission":
                        model.admission_closed = absent
                    elif gate in ("producer", "idle"):
                        setattr(model, gate, absent)
                    elif gate == "callbacks":
                        model.callbacks.add(token)
                    elif gate == "consumers":
                        model.loans[("loan", model.epoch, 99)] = token
                    elif gate == "ledger":
                        model.pending.add(token)
                    else:
                        model.quarantined = True
                    self.rejected(model, "release")
                    mutant = copy.deepcopy(model)
                    guards = mutant.release_guards()
                    self.assertEqual([k for k, v in guards.items() if not v], [gate])
                    mutant.release_guards = lambda: {
                        k: v for k, v in guards.items() if k != gate}
                    mutant.release()
                    with self.assertRaises(AssertionError):
                        self.assertEqual(mutant.resources, model.resources,
                                         "unsafe release must retain resources")

    def test_inv7_quarantine_terminal_with_late_known_returns(self):  # Tests INV-7
        for reason in ("timeout", "unknown-idle", "unknown-owner", "shared-service"):
            with self.subTest(reason=reason):
                model = self.running()
                frame = self.frame(model)
                loan = model.borrow(frame)
                model.prove_frame(frame)
                model.stop()
                resources = model.resources.copy()
                model.quarantine(reason)
                for method in ("release", "prepare", "start", "qbuf"):
                    self.rejected(model, method)
                self.rejected(model, "prepare", actor="other")
                model.retire(loan)
                model.return_frame(frame)
                model.prove("producer", model.epoch)
                model.prove("idle", model.epoch)
                model.stop()
                model.close()
                self.rejected(model, "release")
                self.assertEqual(model.state, "QUARANTINED")
                self.assertEqual(model.resources, resources)

    def test_inv8_clean_stop_and_partial_unexposed_unwind(self):  # Tests INV-8
        model = self.drained()
        model.release()
        self.assertEqual(model.state, "EMPTY")
        self.assertFalse(model.resources)
        # All five prefixes of the four-token dependency-ordered acquisition.
        for count in range(5):
            with self.subTest(acquired=count):
                model = self.prepared(resources=Lifecycle.KINDS[:count])
                acquired = model.resources.copy()
                model.stop()
                model.release()
                self.assertEqual(model.state, "EMPTY")
                self.assertEqual(model.released, list(reversed(acquired)))

    def test_inv6_inv7_post_exposure_start_failure_not_unexposed(self):  # Tests INV-6/7
        model = self.prepared()
        self.assertFalse(model.start(failed=True))
        self.assertEqual(model.state, "STOPPING")
        self.rejected(model, "release")
        model.quarantine("timeout")
        self.assertTrue(model.resources)

    def test_inv1_inv7_reconfigure_and_removed_admission(self):  # Tests INV-1/7
        for state in ("PREPARED", "RUNNING", "STOPPING", "QUARANTINED"):
            model = self.prepared()
            if state != "PREPARED":
                model.start()
            if state in ("STOPPING", "QUARANTINED"):
                model.stop()
            if state == "QUARANTINED":
                model.quarantine("timeout")
            self.rejected(model, "prepare")
        for event in ("suspend", "remove"):
            model = self.running()
            model.stop(ban=event)
            self.rejected(model, "release")
            model.prove("producer", model.epoch)
            model.prove("idle", model.epoch)
            model.release()
            self.rejected(model, "prepare")

    def test_inv5_inv6_bounded_completion_stop_orders(self):  # Tests INV-5/6
        accepted = rejected = 0
        for order in itertools.permutations(("stop", "admit", "finish", "producer")):
            model = self.running()
            token = model.qbuf()
            for event in order:
                before = copy.deepcopy(vars(model))
                try:
                    if event == "producer":
                        model.prove("producer", model.epoch)
                    elif event in ("admit", "finish"):
                        getattr(model, event)(token)
                    else:
                        model.stop()
                except ValueError:
                    rejected += 1
                    self.assertEqual(vars(model), before)
                else:
                    accepted += 1
                # No idle oracle in these traces; release must always refuse.
                self.rejected(model, "release")
            self.assertTrue(model.resources)
        self.assertGreater(accepted, 0)
        self.assertGreater(rejected, 0)

    def test_inv6_inv8_bounded_drain_orders(self):  # Tests INV-6/8
        released = refused = 0
        for order in itertools.permutations(("producer", "idle", "consumer",
                                             "frame", "callback")):
            model = self.running()
            held = self.frame(model)
            loan = model.borrow(held)
            inflight = model.qbuf()
            model.admit(inflight)
            model.stop()
            for index, event in enumerate(order):
                if event in ("producer", "idle"):
                    model.prove(event, model.epoch)
                elif event == "consumer":
                    model.retire(loan)
                elif event == "frame":
                    model.prove_frame(held)
                else:
                    model.finish(inflight)
                    model.prove_frame(inflight)
                    model.return_frame(inflight)
                if held in model.frames and "consumer" in order[:index + 1] and "frame" in order[:index + 1]:
                    model.return_frame(held)
                if index < 4:
                    self.rejected(model, "release")
                    refused += 1
                else:
                    model.release()
                    self.assertEqual(model.state, "EMPTY")
                    self.assertFalse(model.resources)
                    released += 1
        self.assertEqual((released, refused), (120, 480))

    def test_inv3_duplicate_return_negative_control(self):  # Tests INV-3
        model = self.running()
        frame = self.frame(model)
        model.prove_frame(frame)
        model.return_frame(frame)
        # Fault injection: allow one retired checkout to be returned again.
        model.frames[frame] = True
        model.return_frame(frame)
        with self.assertRaises(AssertionError):
            self.assertEqual(model.returns.count(frame), 1)


if __name__ == '__main__':
    unittest.main()
