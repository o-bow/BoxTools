#!/usr/bin/env python3

from datetime import datetime, timezone

import pytest

from boxtools.data.util.dateUtils import (
    add_years,
    date_month_to_month_date_format,
    day_count,
    format_switcher,
    full_date_format,
    get_date_from_ts,
    get_date_no_hour_ts,
    get_date_str,
    get_hour_str,
    get_timestamp_str,
    month_date_to_date_month_format,
    month_range,
    next_month_date,
    today_minus_n_months,
)


class TestMonthRange:
    def test_three_months(self):
        assert month_range('01-2025', 3) == ['2025-01', '2025-02', '2025-03', '2025-04']

    def test_zero_months(self):
        assert month_range('06-2024', 0) == ['2024-06']

    def test_one_month(self):
        assert month_range('12-2024', 1) == ['2024-12', '2025-01']

    def test_year_boundary(self):
        result = month_range('11-2024', 2)
        assert result == ['2024-11', '2024-12', '2025-01']


class TestFormatSwitcher:
    def test_yyyy_mm_to_mm_yyyy(self):
        assert format_switcher('2025-03', 'YYYY-MM', 'MM-YYYY') == '03-2025'

    def test_mm_yyyy_to_yyyy_mm(self):
        assert format_switcher('03-2025', 'MM-YYYY', 'YYYY-MM') == '2025-03'

    def test_month_date_to_date_month(self):
        assert month_date_to_date_month_format('2025-03') == '03-2025'

    def test_date_month_to_month_date(self):
        assert date_month_to_month_date_format('03-2025') == '2025-03'

    def test_roundtrip(self):
        original = '2024-11'
        assert date_month_to_month_date_format(month_date_to_date_month_format(original)) == original


class TestNextMonthDate:
    def test_returns_native_datetime(self):
        result = next_month_date(datetime(2025, 1, 15))
        assert isinstance(result, datetime)

    def test_increments_month(self):
        result = next_month_date(datetime(2025, 1, 15))
        assert result.month == 2
        assert result.year == 2025

    def test_year_rollover(self):
        result = next_month_date(datetime(2024, 12, 1))
        assert result.month == 1
        assert result.year == 2025


class TestDayCount:
    def test_ten_days(self):
        assert day_count(datetime(2025, 1, 1), datetime(2025, 1, 11)) == 10

    def test_same_day(self):
        assert day_count(datetime(2025, 6, 1), datetime(2025, 6, 1)) == 0

    def test_across_months(self):
        assert day_count(datetime(2025, 1, 25), datetime(2025, 2, 4)) == 10


class TestFullDateFormat:
    def test_format(self):
        d = datetime(2025, 3, 7, 14, 5, 9)
        assert full_date_format(d) == '2025/03/07 14:05:09'


class TestAddYears:
    def test_returns_native_datetime(self):
        result = add_years(datetime(2023, 6, 15), 2)
        assert isinstance(result, datetime)

    def test_adds_one_year(self):
        result = add_years(datetime(2023, 6, 15), 1)
        assert result.year == 2024
        assert result.month == 6

    def test_leap_day(self):
        # 2024-02-29 + 1 year → 2025-02-28 (no Feb 29 in 2025)
        result = add_years(datetime(2024, 2, 29), 1)
        assert result.year == 2025
        assert result.month == 2
        assert result.day == 28


class TestTodayMinusNMonths:
    def test_returns_native_datetime(self):
        result = today_minus_n_months(3)
        assert isinstance(result, datetime)

    def test_uses_parameter(self):
        result_3 = today_minus_n_months(3)
        result_6 = today_minus_n_months(6)
        # 6-month shift should be earlier than 3-month shift
        assert result_6 < result_3

    def test_zero(self):
        before = datetime.now().replace(microsecond=0)
        result = today_minus_n_months(0)
        after = datetime.now()
        # result should be approximately now
        assert before <= result.replace(tzinfo=None) <= after


class TestGetDateStr:
    def test_format(self):
        assert get_date_str(datetime(2025, 3, 7)) == '2025-03-07'


class TestGetHourStr:
    def test_format(self):
        assert get_hour_str(datetime(2025, 3, 7, 14, 5, 9)) == '14:05:09'


class TestGetTimestampStr:
    def test_returns_string(self):
        result = get_timestamp_str(datetime(2025, 1, 1, tzinfo=timezone.utc))
        assert isinstance(result, str)
        assert '.' in result or result.isdigit()


class TestGetDateFromTs:
    def test_returns_datetime_with_tz(self):
        result = get_date_from_ts(1700000000000)
        assert isinstance(result, datetime)
        assert result.tzinfo is not None

    def test_known_value(self):
        result = get_date_from_ts(0)
        assert result == datetime(1970, 1, 1, tzinfo=timezone.utc)


class TestGetDateNoHourTs:
    def test_returns_float(self):
        result = get_date_no_hour_ts(datetime(2025, 3, 7, 14, 30, 0))
        assert isinstance(result, float)

    def test_strips_time(self):
        d_with_time = datetime(2025, 3, 7, 14, 30, 0)
        d_midnight = datetime(2025, 3, 7, 0, 0, 0)
        assert get_date_no_hour_ts(d_with_time) == get_date_no_hour_ts(d_midnight)
