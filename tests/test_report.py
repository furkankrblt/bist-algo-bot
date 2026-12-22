from datetime import date

import report
from strategy import Analysis, Signal

TODAY = date(2026, 12, 22)


def make_analysis(data_date=TODAY):
    return Analysis(10.0, 9.0, 8.0, 7.0, Signal.BUY, data_date)


def test_report_lists_analyses_and_failures():
    text = report.build_messages({"ASELS.IS": make_analysis()}, {"SASA.IS": report.NO_DATA}, TODAY)[0]
    assert "HİSSE: ASELS" in text
    assert "21 Günlük Ort.: 7.00 TL" in text
    assert "SASA: Veri alınamadı" in text
    assert "Bugüne ait veri yok" not in text


def test_old_data_is_flagged():
    analyses = {"ASELS.IS": make_analysis(date(2026, 12, 21))}
    assert "Bugüne ait veri yok" in report.build_messages(analyses, {}, TODAY)[0]


def test_lagging_symbol_is_flagged():
    analyses = {"ASELS.IS": make_analysis(), "SASA.IS": make_analysis(date(2026, 12, 18))}
    text = report.build_messages(analyses, {}, TODAY)[0]
    assert text.count("Eski veri: 18.12.2026") == 1


def test_report_works_when_everything_fails():
    text = report.build_messages({}, {"ASELS.IS": report.NO_DATA}, TODAY)[0]
    assert "analiz yapılamadı" in text


def test_long_report_is_split_without_losing_symbols():
    analyses = {f"S{number:03}.IS": make_analysis() for number in range(100)}
    messages = report.build_messages(analyses, {}, TODAY)
    assert len(messages) > 1
    assert all(report.telegram_length(message) <= report.MESSAGE_LIMIT for message in messages)
    assert "\n".join(messages).count("HİSSE: ") == 100
