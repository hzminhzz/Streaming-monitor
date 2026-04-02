from app.config import InferenceConfig
from app.types import FrameObservation, ParsedPosition, Side
from inference.state_machine import TradeStateMachine


def make_observation(frame_id: int, side: Side) -> FrameObservation:
    return FrameObservation(
        frame_id=frame_id,
        captured_at="2026-04-02T00:00:00Z",
        roi_observations={},
        symbol_text="ES",
        parsed_position=ParsedPosition(raw_text=side, side=side, qty=1.0, confidence=0.9),
        final_confidence=0.9,
        missing_data=False,
    )


def test_emits_enter_after_persistence() -> None:
    machine = TradeStateMachine(InferenceConfig(persistence_frames=2))
    assert machine.step(make_observation(1, "LONG"), 1.0) is None
    event = machine.step(make_observation(2, "LONG"), 2.0)
    assert event is not None
    assert event.event_type == "ENTER_LONG"


def test_emits_exit_after_flat_transition() -> None:
    machine = TradeStateMachine(InferenceConfig(persistence_frames=1))
    machine.step(make_observation(1, "LONG"), 1.0)
    event = machine.step(make_observation(2, "FLAT"), 5.0)
    assert event is not None
    assert event.event_type == "EXIT_POSITION"
