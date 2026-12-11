"""The chinchón run-of-N go-out (decision 0053): a run of 7 wins the deal."""

from parlorlab.melding import _has_run


def test_run_of_seven_detected():
    """A run of seven consecutive same-suit cards is a chinchón."""
    run7 = ("AH", "2H", "3H", "4H", "5H", "6H", "7H")
    assert _has_run(run7, 7) is True


def test_run_of_seven_not_eight():
    run7 = ("AH", "2H", "3H", "4H", "5H", "6H", "7H")
    assert _has_run(run7, 8) is False


def test_six_is_not_seven():
    run6 = ("AH", "2H", "3H", "4H", "5H", "6H")
    assert _has_run(run6, 7) is False


def test_run_in_either_suit_counts():
    """The run may be in any suit; a second suit's cards don't break it."""
    mixed = ("AH", "2H", "3H", "4H", "5H", "6H", "7H", "KC", "2C")
    assert _has_run(mixed, 7) is True


def test_no_run():
    scattered = ("AH", "KC", "3H", "QD", "5S", "7C", "9D")
    assert _has_run(scattered, 7) is False


def test_aces_low_no_wrap():
    """Aces are low (RANKS ladder); K-A does not wrap into a run."""
    # A, K, Q are not consecutive (A is below 2, K is above Q but the run
    # A-K-Q would need K,A,2 which the ladder does not wrap).
    wrap = ("AH", "KH", "QH")
    assert _has_run(wrap, 3) is False
