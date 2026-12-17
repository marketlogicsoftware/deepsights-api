"""
Unit tests for null-tolerant parsing of userclient answer and report responses (no network).

An answer that finishes as FINISHED_WITH_BUSINESS_ERROR (no evidence found) comes back
with "summary": null. The API may also send null for other nested objects; explicit
nulls must be treated like missing keys instead of raising AttributeError.
"""

import pytest

from deepsights.userclient.resources.answersV2.answerV2 import AnswerV2Resource
from deepsights.userclient.resources.reports.report import ReportResource


class _DummyAPI:
    def __init__(self, response):
        self._response = response

    def get(self, path, params=None, timeout=None, expected_statuscodes=None):
        return self._response


def _answer_response(context_overrides=None):
    context = {
        "input": "What do consumers think about X?",
        "summary": None,
        "avs_results": None,
        "srs_results": None,
        "sns_results": None,
        "avs_suggestions": None,
        "srs_suggestions": None,
        "sns_suggestions": None,
    }
    context.update(context_overrides or {})
    return {
        "permission_validation_result": "ALLOWED",
        "answer_v2": {
            "minion_job": {"id": "ans-1", "status": "FINISHED_WITH_BUSINESS_ERROR"},
            "context": context,
        },
    }


def test_answer_get_null_summary_returns_answer_without_text():
    answer = AnswerV2Resource(api=_DummyAPI(_answer_response())).get("ans-1")

    assert answer.id == "ans-1"
    assert answer.status == "FINISHED_WITH_BUSINESS_ERROR"
    assert answer.question == "What do consumers think about X?"
    assert answer.answer is None
    assert answer.watchouts is None
    assert answer.document_sources == []
    assert answer.secondary_sources == []
    assert answer.news_sources == []


def test_answer_get_parses_summary():
    response = _answer_response({"summary": {"answer": "The answer", "watchouts": "Careful"}})
    answer = AnswerV2Resource(api=_DummyAPI(response)).get("ans-1")

    assert answer.answer == "The answer"
    assert answer.watchouts == "Careful"


@pytest.mark.parametrize(
    "response",
    [
        {"permission_validation_result": "RESTRICTED", "restricted_answer_v2": None},
        {"answer_v2": None},
        {"answer_v2": {"minion_job": None, "context": None}},
    ],
    ids=["restricted-null", "answer-v2-null", "minion-job-and-context-null"],
)
def test_answer_get_null_nested_objects_do_not_raise_attribute_error(response):
    # With everything null, required fields are missing, so pydantic may reject the
    # model; what must not happen is a crash while reading the response.
    try:
        AnswerV2Resource(api=_DummyAPI(response)).get("ans-1")
    except AttributeError as e:  # pragma: no cover - this is the regression
        pytest.fail(f"AttributeError on null nested object: {e}")
    except Exception:
        pass


def test_report_get_null_context_and_minion_job_do_not_raise_attribute_error():
    response = {"desk_research": {"minion_job": None, "context": None}}
    try:
        ReportResource(api=_DummyAPI(response)).get("rep-1")
    except AttributeError as e:  # pragma: no cover - this is the regression
        pytest.fail(f"AttributeError on null nested object: {e}")
    except Exception:
        pass


def test_report_get_null_summary():
    response = {
        "permission_validation_result": "ALLOWED",
        "desk_research": {
            "minion_job": {"id": "rep-1", "status": "FINISHED_WITH_BUSINESS_ERROR"},
            "context": {"input": "Question", "topic": None, "summary": None},
        },
    }
    report = ReportResource(api=_DummyAPI(response)).get("rep-1")

    assert report.id == "rep-1"
    assert report.summary is None
    assert report.document_sources == []
