#!/usr/bin/env python3

import arrow
from datetime import datetime, timezone

"""
Date utility functions
"""


def month_range(start_date, duration_in_months):
    start = arrow.get(start_date, 'MM-YYYY')
    end = start.shift(months=int(duration_in_months))
    result = []
    current = start
    while current <= end:
        result.append(current.format('YYYY-MM'))
        current = current.shift(months=1)
    return result


def month_date_to_date_month_format(date):
    return format_switcher(date, 'YYYY-MM', 'MM-YYYY')


def date_month_to_month_date_format(date):
    return format_switcher(date, 'MM-YYYY', 'YYYY-MM')


def format_switcher(date, src_format, output_format):
    return arrow.get(date, src_format).format(output_format)


def next_month_date(start_date) -> datetime:
    return arrow.get(start_date).shift(months=1).datetime


def day_count(start_date, end_date):
    return (end_date - start_date).days


# yyyy/mm/dd HH:MM:SS
def full_date_format(date):
    return date.strftime("%Y/%m/%d %H:%M:%S")


def add_years(date, nb_years) -> datetime:
    return arrow.get(date).shift(years=int(nb_years)).datetime


def today_minus_n_months(nb_minus) -> datetime:
    return arrow.now().shift(months=-nb_minus).datetime


def get_date_str(date: datetime = datetime.today()) -> str:
    return date.strftime('%Y-%m-%d')


def get_hour_str(date: datetime = datetime.today()) -> str:
    return date.strftime('%H:%M:%S')


def get_timestamp_str(date: datetime = datetime.today()) -> str:
    return str(date.timestamp())


def get_date_from_ts(ts) -> datetime:
    return datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc)


def get_date_no_hour_ts(date: datetime = datetime.today()):
    return date.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
