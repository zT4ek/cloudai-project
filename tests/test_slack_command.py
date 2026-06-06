from src.channel.slack_command import parse_command_args


def test_parse_empty_returns_none():
    assert parse_command_args("", now=1_000_000.0) == (None, None)


def test_parse_name_only():
    assert parse_command_args("영희", now=1_000_000.0) == (None, "영희")


def test_parse_time_tokens():
    now = 1_000_000.0
    assert parse_command_args("30m", now=now) == (now - 1800, None)
    assert parse_command_args("2h", now=now) == (now - 7200, None)
    assert parse_command_args("1일", now=now) == (now - 86400, None)


def test_parse_time_and_name_together():
    now = 1_000_000.0
    oldest, name = parse_command_args("2h 영희", now=now)
    assert oldest == now - 7200
    assert name == "영희"


def test_parse_today_is_midnight_before_now():
    now = 1_000_000.0
    oldest, name = parse_command_args("오늘", now=now)
    assert oldest is not None and oldest <= now
    assert name is None
