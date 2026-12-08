from retry.backoff import delay_for


def test_grows():
    assert delay_for(0) == 0.5
    assert delay_for(1) == 1.0
    assert delay_for(2) == 2.0
