from retry.backoff import delay_for


def test_cap_applied():
    assert delay_for(0) == 0.5
    assert delay_for(1) == 1.0
    # With a 30s cap, high attempts saturate at 30.
    assert delay_for(20) == 30.0
    assert delay_for(10, max_delay=4) == 4.0


def test_default_cap_is_30():
    assert delay_for(100) == 30.0
