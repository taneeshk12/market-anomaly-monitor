from datetime import date, datetime

import pytest

from analysis import ea_mpd


def test_dates_are_read_from_both_storage_formats():
    assert ea_mpd.parse_day(datetime(2023, 10, 26)) == date(2023, 10, 26)
    assert ea_mpd.parse_day("14/12/2023") == date(2023, 12, 14)
    assert ea_mpd.parse_day("date") is None


def test_a_file_with_another_checksum_is_refused(tmp_path):
    wrong = tmp_path / "x.xlsx"
    wrong.write_bytes(b"not the checked version")
    with pytest.raises(SystemExit):
        ea_mpd.read(wrong)
