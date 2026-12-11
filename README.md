# logpulse

**Log dosyalarını canlı izle, ani hata artışlarını yakala.**

Sıfır bağımlılık — sadece Python standart kütüphanesi. Terminalde renkli,
canlı bir panel; ani ERROR/WARN patlamalarında alarm.

## Kurulum

```bash
pip install .
# veya kurmadan:
python3 -m logpulse scan app.log
```

## Kullanım

```bash
# dosyayı tara, seviye dağılımını göster
logpulse scan app.log

# JSON çıktı
logpulse scan app.log --json

# canlı izle (yeni satırları takip eder)
logpulse watch app.log

# dosyanın başından oku, 5 saniyelik pencerede izle
logpulse watch app.log --from-start --window 5

# 30 saniye izle, sonra çık (test/demo için)
logpulse watch app.log --from-start --duration 30
```

### Örnek çıktı

```
logpulse · app.log
süre 00:42 · toplam 1204 satır · pencere 10s · eşik 3x

  ERROR    ######################    42
  WARN     ######................    12
  INFO     ........................     3
  DEBUG    ........................     1

son alarmlar
  ! 20:01:36 ERROR: son pencerede 8 olay (normal ~1.5, 5.3x)
```

## Anomali nasıl tespit edilir

Bir seviyenin son `window` saniyedeki olay sayısı, önceki
`baseline-windows` pencerenin ortalamasıyla karşılaştırılır. Alarm koşulu:

```
son_pencere > max(ort_geçmiş × threshold, ort_geçmiş + 3)
ve son_pencere >= min-count
```

Neden `+3`? Düzenli trafikte pencere sınırları küçük dalgalanmalar yaratır;
bu marj yanlış alarmları eler. Sessizlikten gelen ani patlama (geçmiş = 0)
yine de yakalanır.

Aynı seviye için `cooldown` saniye boyunca tekrar alarm üretilmez — log
fırtınasında panel alarmla dolmaz.

| Parametre | Varsayılan | Ne işe yarar |
|---|---|---|
| `--window` | 10 sn | Dikkate alınan pencere |
| `--baseline-windows` | 6 | Kaç pencere geçmiş referans |
| `--threshold` | 3.0 | Kaç kat artış anormal |
| `--min-count` | 3 | Alarm için en az olay |
| `--cooldown` | 15 sn | Aynı seviye için sessizlik süresi |
| `--interval` | 1 sn | Ekran yenileme aralığı |

## Seviye ayrıştırma

`TRACE`, `DEBUG`, `INFO`, `NOTICE`, `WARN`, `ERROR`, `CRITICAL` tanınır;
`WARNING→WARN`, `FATAL→CRITICAL` gibi eşlemeler yapılır. Seviye yoksa satır
`OTHER` sayılır. Zaman damgası da okunur (ISO ve common log format), `scan`
çıktısında aralık olarak gösterilir.

## Test

```bash
python3 -m unittest discover -s tests -t . -v
```

20 test: seviye/timestamp ayrıştırma, anomali eşiği, cooldown, pencere sayımı,
çubuk/panel çıktısı.

## Sınırlar

- Log dosyası `tail` edilir; log rotation olursa dosyayı yeniden açmak gerekir.
- Anomali tespiti olay sayısına dayanır; log satırındaki zaman damgası değil
  okuma anı kullanılır.
- Tek dosya izler; çoklu dosya/glob desteği yok.

## Lisans

MIT — [LICENSE](LICENSE)
