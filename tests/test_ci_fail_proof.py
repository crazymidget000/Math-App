def test_deliberate_failure_for_issue_47():
    raise AssertionError("Temporary #47 proof that a red ci check cannot merge")
