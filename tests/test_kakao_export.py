from src.channel.kakao_export import convert_export_text


def test_convert_mac_csv_joins_multiline_and_drops_system_rows():
    content = (
        "﻿Date,User,Message\n"
        '2026-06-12 15:43:38,"김영택","김영택님이 김종광님을 초대했습니다."\n'
        '2026-06-12 15:43:54,"김종광","레이아웃 작업 완료했습니다.\n'
        '내일까지 테스트하겠습니다."\n'
    )

    assert convert_export_text(content) == (
        "[15:43] 김종광 : 레이아웃 작업 완료했습니다. 내일까지 테스트하겠습니다."
    )


def test_convert_windows_txt_joins_multiline_and_skips_headers():
    content = (
        "test 님과 카카오톡 대화\n"
        "저장한 날짜 : 2026-06-12 15:55:58\n"
        "\n"
        "--------------- 2026년 6월 12일 금요일 ---------------\n"
        "김영택님이 김종광님을 초대했습니다.\n"
        "[김종광] [오후 3:43] 레이아웃 작업 완료했습니다.\n"
        "이어지는 줄입니다.\n"
        "[최유탁(소프트 22)] [오후 3:44] API 배포 완료했습니다.\n"
    )

    assert convert_export_text(content) == (
        "[오후 3:43] 김종광 : 레이아웃 작업 완료했습니다. 이어지는 줄입니다.\n"
        "[오후 3:44] 최유탁(소프트 22) : API 배포 완료했습니다."
    )


def test_convert_passes_through_already_supported_format():
    content = "[15:43] 김종광 : 레이아웃 작업 완료했습니다.\n이상한 줄\n"

    assert convert_export_text(content) == "[15:43] 김종광 : 레이아웃 작업 완료했습니다."


def test_convert_returns_empty_for_unknown_format():
    assert convert_export_text("그냥 텍스트 파일입니다.\n안녕하세요.\n") == ""
