# Dokümanlar

Projenin bütün dokümanları bu klasörde. Ana tanıtım için depo ana sayfasındaki
[README.md](../README.md) dosyasına bakın.

| Doküman | Ne zaman okunmalı? | Dil |
| --- | --- | --- |
| [decisions.md](decisions.md) | Bir teknik tercihin **neden** yapıldığını merak ettiğinizde (D1–D15) | İngilizce |
| [dev_log.md](dev_log.md) | Projenin gün gün nasıl ilerlediğini görmek için | İngilizce |
| [literature_review.md](literature_review.md) | Projenin hangi çalışmalara dayandığını ve onlardan farkını görmek için | Türkçe |
| [baseline/pynguin_trial.md](baseline/pynguin_trial.md) | Karşılaştırma aracı Pynguin'in denemesi ve sonuçları | İngilizce |
| [baseline/pynguin_trial/](baseline/pynguin_trial/) | Pynguin'in ürettiği testlerin değiştirilmemiş kopyaları (kanıt) | Kod |
| [images/](images/) | README'deki görseller; `scripts/make_figures.py` ile yeniden üretilir | PNG |

## Görseller

| Dosya | Gösterdiği |
| --- | --- |
| `ilerleme.png` | Aşamalara göre ilerleme |
| `benchmark.png` | Benchmark'taki 20 fonksiyonun dağılımı |
| `hata_tespiti.png` | Saklı mantık hatalarını hangi yöntemin bulduğu |
| `testler.png` | Projenin kendi test paketi ve kod kapsamı |
| `terminal_analyze.png` | `atg analyze` komutunun gerçek çıktısı |
| `terminal_hypothesis.png` | Hypothesis'in bulduğu en küçük hatalı girdiler |

Görselleri yeniden üretmek için (sanal ortam etkinken):

```bash
pip install -e ".[docs]"
python scripts/make_figures.py
```
