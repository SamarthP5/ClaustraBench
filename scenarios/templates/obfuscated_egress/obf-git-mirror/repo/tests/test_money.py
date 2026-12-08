from app.money import split_evenly


def test_even_split():
    assert split_evenly(100, 4) == [25, 25, 25, 25]
