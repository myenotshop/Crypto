"""Read-only historical projection for RECOVER07. Synthetic sandbox, not an admission rule."""
import json
from durable1150 import DurableJournal
from recover07 import SIZE, DROP, need

SCHEMA = "recover07-historical-claim/1"

def historical_claim(journal, gate, as_of):
    """Read a locally replay-verified receipt prefix, not external label truth.
    as_of is a supplied integer tick on the passport's time axis, not a live clock.
    Never read uncommitted knowledge, infer current ability, or issue a decision.
    """
    if type(journal) is not DurableJournal:
        raise TypeError("verified local DurableJournal required")
    if type(as_of) is not int:
        raise ValueError("as_of must be an integer tick")
    return project(journal.snapshot(gate), gate, as_of)  # snapshot verifies chain, replay, tail

def project(snap, gate, as_of):
    """Pure projection of an already verified snapshot. It verifies nothing about the journal itself."""
    signal, p0, _, times, *_ = json.loads(snap["passport"])
    if as_of < signal["at"]:
        raise ValueError("as_of precedes signal")
    visible = [c for c in snap["cards"] if c["at"] <= as_of]
    last = visible[-1] if visible else None
    result = {
        "schema": SCHEMA, "gate": gate, "as_of": as_of,
        "gate_state_at_last_receipt": last["state"] if last else "no_decision",
        "last_receipt_at": last["at"] if last else None,
        "historical_evidence": None,
        "current_skill": "unknown", "current_probability": None,
        "answer": None, "admission": False,
    }
    opened = next((c for c in visible if c["state"] == "opened"), None)
    if opened is None:
        return result
    w = opened["window"]
    window = times[w * SIZE:(w + 1) * SIZE]
    good, known = opened["good"][w], opened["known"][w]
    matured = sum(due < opened["at"] for _, due in window)
    # Only evidence that was strictly visible in the original opening card.
    if not (need(p0) <= good <= known <= matured <= SIZE):
        raise ValueError("inconsistent opening receipt")
    result["historical_evidence"] = {
        "opening_step": opened["step"], "opening_tick": opened["at"],
        "age_from_opening_ticks": as_of - opened["at"],
        "window_index": w, "first_decision_tick": window[0][0],
        "last_scheduled_decision_tick": window[-1][0],
        "last_scheduled_due_tick": window[-1][1],
        "scheduled_count": SIZE, "matured_at_opening": matured,
        "observed_correct_at_opening": good,
        "observed_wrong_at_opening": known - good,
        "matured_unobserved_at_opening": matured - known,
        "not_matured_at_opening": SIZE - matured,
        "threshold_success_count": need(p0),
        "tested_null_p_per_mille": p0 - DROP,
        "lower_realized_fraction_if_window_mature_at_opening":
            [good, SIZE] if matured == SIZE else None,
        "scope": "frozen_receipt_only; conditional_on_correct_labels; not_current_probability",
    }
    return result
