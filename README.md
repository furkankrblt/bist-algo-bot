# BIST Algo Bot

Borsa İstanbul hisselerini her gün 5-14-21 günlük hareketli ortalama stratejisiyle tarayan ve AL / SAT / İZLE raporunu Telegram'dan gönderen Python uygulaması.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Veri](https://img.shields.io/badge/Veri-Yahoo%20Finance-purple)
![Bildirim](https://img.shields.io/badge/Bildirim-Telegram-2CA5E0)

## Özellikler

- `settings.json` içindeki hisselerin son 60 günlük kapanış verisini `yfinance` ile çeker.
- 5, 14 ve 21 günlük basit hareketli ortalamaları (SMA) hesaplayıp her hisse için sinyal üretir.
- Tüm sonuçları tek bir Telegram mesajında toplar.
- Chat ID tanımlı değilse bota gelen son mesajdan bulur.
- Windows Görev Zamanlayıcı ile her gün otomatik çalışır.
- Telegram kimlik bilgilerini koddan ayrı, `.env` dosyasında tutar.

## Strateji

| Koşul | Sinyal |
| --- | --- |
| SMA5 > SMA14 ve SMA14 > SMA21 | 🟢 AL |
| SMA5 < SMA14 | 🔴 SAT |
| Diğer durumlar | 🟡 İZLE |

Sinyal, trendin o günkü durumunu gösterir. Koşul sürdükçe aynı sinyal her gün tekrarlanır.

## Örnek rapor

Değerler temsilidir.

```text
🤖 GÜNLÜK BORSA ANALİZİ
Veri tarihi: 22.12.2026
----------------
HİSSE: ASELS
Kapanış: 139.00 TL
5 Günlük Ort.: 137.00 TL
14 Günlük Ort.: 132.50 TL
21 Günlük Ort.: 129.00 TL
Durum: 🟢 AL (YÜKSELEN TREND)
----------------
⚠️ ANALİZ EDİLEMEYENLER
SASA: Veri alınamadı
```

## Mimari

```mermaid
flowchart LR
    A[Görev Zamanlayıcı] --> B[main.py]
    C[settings.json] --> B
    D[.env] --> B
    B --> E[data_fetcher.py]
    E --> F[Yahoo Finance]
    B --> G[strategy.py]
    B --> H[report.py]
    B --> I[telegram_client.py]
    I --> J[Telegram Bot API]
```

| Dosya | Görev |
| --- | --- |
| `main.py` | Akışı yönetir, hataları yakalar, log tutar |
| `data_fetcher.py` | Kapanış verilerini çeker, eksik günleri ayıklar |
| `strategy.py` | Ortalamaları hesaplar, sinyal üretir |
| `report.py` | Türkçe rapor metnini oluşturur, uzun mesajları böler |
| `backtest.py` | Stratejiyi geçmiş veride dener |
| `telegram_client.py` | Mesaj gönderir, Chat ID bulur |
| `settings.json` | Takip edilen hisseler |
| `.env.example` | Ortam değişkenleri şablonu |
| `bot_calistir.bat` | Görev Zamanlayıcı için başlatıcı |
| `tests/` | Birim testleri |

## Hata yönetimi

- Verisi alınamayan veya 21 günden kısa geçmişi olan hisse raporda ayrıca listelenir, diğer hisseler etkilenmez.
- Bugüne ait veri yoksa rapor bunu açıkça belirtir.
- Geçici Telegram hatalarında istek en fazla 3 kez denenir. Gönderim başarısızsa program hata koduyla kapanır.
- Token hata mesajlarına ve loglara yazılmaz.
- Çalışma kaydı `logs/bot.log`, `.bat` ile son çalıştırmanın hata çıktısı `logs/errors.log` dosyasındadır.

## Kurulum

Python 3.12 önerilir.

```bash
git clone https://github.com/furkankrblt/bist-algo-bot.git C:\BIST-Algo-Bot
cd C:\BIST-Algo-Bot
pip install -r requirements.txt
copy .env.example .env
```

1. Telegram'da [@BotFather](https://t.me/BotFather) ile bir bot oluşturun ve token'ı `.env` dosyasındaki `TELEGRAM_TOKEN` satırına yazın.
2. Botunuza herhangi bir mesaj gönderin.
3. `python main.py` komutunu çalıştırın. Program Chat ID'nizi ekrana yazar.
4. Bu sayıyı `TELEGRAM_CHAT_ID` satırına ekleyip programı yeniden çalıştırın.

## Hisse listesi

`settings.json` dosyasını düzenleyin. BIST kodlarının sonuna `.IS` eklenir:

```json
{
    "symbols": ["ASELS.IS", "BIMAS.IS"]
}
```

## Otomatik çalıştırma

`bot_calistir.bat` dosyasını Windows Görev Zamanlayıcı'da günlük bir göreve bağlayın (ör. her gün 18:45). Dosya kendi klasöründe çalıştığı için yol ayarı gerekmez.

## Backtest

```bash
python backtest.py
python backtest.py --period 3y --cost 0.001
```

Aynı veride üç yaklaşımı karşılaştırır:

| Yaklaşım | Alış | Satış |
| --- | --- | --- |
| Mevcut kural | SMA5 > SMA14 > SMA21 | SMA5 < SMA14 |
| Sıkı SAT | SMA5 > SMA14 > SMA21 | SMA5 < SMA14 < SMA21 |
| Al-tut | İlk gün | Son gün |

- Sinyal gün sonunda oluşur, işlem ertesi günün açılış fiyatıyla yapılır.
- Her alış ve satışta varsayılan %0,2 maliyet düşülür.
- İZLE sinyalinde mevcut pozisyon korunur.
- Dönem sonunda açık kalan pozisyon son kapanışta satılmış sayılır.
- Nakitte beklerken faiz geliri hesaplanmaz. Getiriler nominaldir, enflasyondan arındırılmamıştır.
- Hisse listesi bugünden geriye bakılarak seçildiği için sonuçlar olduğundan iyi görünebilir.

Ayrıntılı sonuçlar `data/backtest_results.csv` dosyasına yazılır.

## Testler

```bash
pip install -r requirements-dev.txt
pytest
```

Testler internet bağlantısı veya Telegram hesabı gerektirmez.

## Güvenlik

`.env` dosyası `.gitignore` kapsamındadır ve depoya eklenmemelidir. Token açığa çıkarsa BotFather'da `/revoke` ile yenileyin.

## Yasal uyarı

Bu proje eğitim amaçlıdır. Ürettiği sinyaller yatırım tavsiyesi değildir. Yahoo Finance verileri gecikmeli veya hatalı olabilir.
