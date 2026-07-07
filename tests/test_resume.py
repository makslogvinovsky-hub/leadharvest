import json

import pytest

from leadharvest.resume import (
    STATUS_COMPLETED,
    STATUS_IN_PROGRESS,
    ProgressState,
    StateCorruptedError,
    plan_resume,
    progress_path,
)


def make_state(tmp_path, out_name="result.xlsx", **overrides) -> ProgressState:
    defaults = dict(
        site="books",
        out_path=str(tmp_path / out_name),
        requested_pages=10,
        delay=1.0,
    )
    defaults.update(overrides)
    return ProgressState(**defaults)


def test_save_and_load_roundtrip(tmp_path):
    state = make_state(tmp_path)
    state.completed_pages = 3
    state.items.append({"product_url": "https://a", "title": "A"})
    state.save()

    assert progress_path(state.out_path).exists()

    loaded = ProgressState.load(state.out_path)
    assert loaded is not None
    assert loaded.completed_pages == 3
    assert loaded.items == [{"product_url": "https://a", "title": "A"}]
    assert loaded.status == STATUS_IN_PROGRESS


def test_load_returns_none_when_no_state_file(tmp_path):
    assert ProgressState.load(str(tmp_path / "missing.xlsx")) is None


def test_no_resume_no_state_is_fresh_silent(tmp_path):
    decision = plan_resume(resume=False, existing=None, requested_pages=10, requested_site="books")
    assert decision.action == "fresh_silent"
    assert decision.message is None
    assert decision.start_page == 1
    assert decision.effective_pages == 10


def test_no_resume_in_progress_state_warns_and_starts_fresh(tmp_path):
    state = make_state(tmp_path, completed_pages=4, status=STATUS_IN_PROGRESS)
    decision = plan_resume(resume=False, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "fresh_warn_in_progress"
    assert "4 of 10" in decision.message
    assert decision.start_page == 1
    assert decision.state is None


def test_no_resume_completed_state_warns_and_starts_fresh(tmp_path):
    state = make_state(tmp_path, status=STATUS_COMPLETED, stats={"total_items": 200, "duplicates_skipped": 0})
    decision = plan_resume(resume=False, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "fresh_warn_completed"
    assert "200 records" in decision.message
    assert decision.start_page == 1


def test_resume_no_state_starts_fresh_without_error(tmp_path):
    decision = plan_resume(resume=True, existing=None, requested_pages=10, requested_site="books")
    assert decision.action == "fresh_no_previous"
    assert decision.start_page == 1
    assert decision.effective_pages == 10


def test_resume_in_progress_continues_from_next_page(tmp_path):
    state = make_state(tmp_path, completed_pages=4, status=STATUS_IN_PROGRESS)
    decision = plan_resume(resume=True, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "continue"
    assert decision.start_page == 5
    assert decision.effective_pages == 10
    assert decision.state is state


def test_resume_in_progress_adopts_larger_page_target(tmp_path):
    state = make_state(tmp_path, completed_pages=4, requested_pages=10, status=STATUS_IN_PROGRESS)
    decision = plan_resume(resume=True, existing=state, requested_pages=6, requested_site="books")
    assert decision.action == "continue"
    assert decision.effective_pages == 10
    assert "differs" in decision.message


def test_resume_completed_state_is_a_no_op(tmp_path):
    state = make_state(
        tmp_path,
        completed_pages=10,
        status=STATUS_COMPLETED,
        stats={"total_items": 200, "duplicates_skipped": 0},
    )
    decision = plan_resume(resume=True, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "already_complete"
    assert "200 records" in decision.message
    assert decision.state is state


def test_resume_with_mismatched_site_on_in_progress_state_is_refused(tmp_path):
    state = make_state(tmp_path, site="otherstore", completed_pages=4, status=STATUS_IN_PROGRESS)
    decision = plan_resume(resume=True, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "site_mismatch"
    assert "otherstore" in decision.message
    assert "books" in decision.message
    assert decision.state is None


def test_resume_with_mismatched_site_on_completed_state_is_refused(tmp_path):
    state = make_state(
        tmp_path,
        site="otherstore",
        completed_pages=10,
        status=STATUS_COMPLETED,
        stats={"total_items": 200, "duplicates_skipped": 0},
    )
    decision = plan_resume(resume=True, existing=state, requested_pages=10, requested_site="books")
    assert decision.action == "site_mismatch"
    assert "otherstore" in decision.message
    assert "books" in decision.message
    assert decision.state is None


def test_load_raises_state_corrupted_error_for_invalid_json(tmp_path):
    out_path = str(tmp_path / "result.xlsx")
    progress_path(out_path).write_text("{not valid json", encoding="utf-8")

    with pytest.raises(StateCorruptedError):
        ProgressState.load(out_path)


def test_load_raises_state_corrupted_error_for_wrong_shape(tmp_path):
    out_path = str(tmp_path / "result.xlsx")
    progress_path(out_path).write_text(json.dumps({"unexpected": "shape"}), encoding="utf-8")

    with pytest.raises(StateCorruptedError):
        ProgressState.load(out_path)
