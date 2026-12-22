from strategy import LONG_WINDOW, MEDIUM_WINDOW, SHORT_WINDOW, Signal

MESSAGE_LIMIT = 4096
SEPARATOR = "\n----------------\n"
DATE_FORMAT = "%d.%m.%Y"
NO_DATA = "Veri alınamadı"
SHORT_HISTORY = f"Yeterli geçmiş veri yok (en az {LONG_WINDOW} gün gerekli)"

SIGNAL_LABELS = {
    Signal.BUY: "🟢 AL (YÜKSELEN TREND)",
    Signal.SELL: "🔴 SAT (ZAYIFLAYAN TREND)",
    Signal.WATCH: "🟡 İZLE (PİYASA KARARSIZ)",
}


def display_name(symbol):
    return symbol.removesuffix(".IS")


def format_header(latest_date, today):
    header = "🤖 GÜNLÜK BORSA ANALİZİ"
    if latest_date is None:
        return f"{header}\n⚠️ Hiçbir hisse için analiz yapılamadı."
    header += f"\nVeri tarihi: {latest_date.strftime(DATE_FORMAT)}"
    if latest_date < today:
        header += "\n⚠️ Bugüne ait veri yok. Borsa kapalı olabilir veya veri henüz gelmemiştir."
    return header


def format_analysis(symbol, analysis, latest_date):
    lines = [
        f"HİSSE: {display_name(symbol)}",
        f"Kapanış: {analysis.price:.2f} TL",
        f"{SHORT_WINDOW} Günlük Ort.: {analysis.sma_short:.2f} TL",
        f"{MEDIUM_WINDOW} Günlük Ort.: {analysis.sma_medium:.2f} TL",
        f"{LONG_WINDOW} Günlük Ort.: {analysis.sma_long:.2f} TL",
        f"Durum: {SIGNAL_LABELS[analysis.signal]}",
    ]
    if analysis.data_date < latest_date:
        lines.append(f"⚠️ Eski veri: {analysis.data_date.strftime(DATE_FORMAT)}")
    return "\n".join(lines)


def format_failures(failures):
    lines = [f"{display_name(symbol)}: {reason}" for symbol, reason in failures.items()]
    return "\n".join(["⚠️ ANALİZ EDİLEMEYENLER", *lines])


def telegram_length(text):
    return len(text.encode("utf-16-le")) // 2


def pack_blocks(blocks, limit=MESSAGE_LIMIT):
    messages = []
    current = ""
    for block in blocks:
        candidate = f"{current}{SEPARATOR}{block}" if current else block
        if current and telegram_length(candidate) > limit:
            messages.append(current)
            current = block
        else:
            current = candidate
    if current:
        messages.append(current)
    return messages


def build_messages(analyses, failures, today):
    latest_date = max((item.data_date for item in analyses.values()), default=None)
    blocks = [format_header(latest_date, today)]
    blocks += [format_analysis(symbol, item, latest_date) for symbol, item in analyses.items()]
    if failures:
        blocks.append(format_failures(failures))
    return pack_blocks(blocks)
