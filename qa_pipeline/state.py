from typing import TypedDict


class QAState(TypedDict, total=False):
    test_cases: list[dict]
    ui_map: dict
    results: list[dict]
    run_errors: str
    attempt: int
    pass_rate: float
    history: list[dict]
    report: str
    message: str
