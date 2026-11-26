"""Unit tests for pure scoring/motivation logic (no DB)."""

from app.services.scoring import motivation_message, percentage


class TestPercentage:
    def test_zero_total_is_zero(self) -> None:
        assert percentage(0, 0) == 0

    def test_rounds_to_nearest_int(self) -> None:
        assert percentage(1, 3) == 33
        assert percentage(2, 3) == 67

    def test_full_marks(self) -> None:
        assert percentage(5, 5) == 100


class TestMotivationMessage:
    def test_perfect_score(self) -> None:
        assert "Perfect" in motivation_message(5, 5)

    def test_high_band_at_80_percent(self) -> None:
        assert motivation_message(4, 5) == "Great work!"

    def test_mid_band_at_50_percent(self) -> None:
        assert motivation_message(1, 2) == "Nice effort — keep practicing!"

    def test_low_band_below_50_percent(self) -> None:
        assert "Keep going" in motivation_message(1, 5)
