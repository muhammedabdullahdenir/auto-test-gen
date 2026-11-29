# auto-test-gen (`atg`): Otomatik Test Senaryosu Üretimi

> **English version:** [README.en.md](README.en.md)

`atg`, Python fonksiyonları için **otomatik test üreten** bir araçtır. Bir fonksiyonun
dokümantasyonunu (docstring) ve tip ipuçlarını okur, bunlardan pytest testleri üretir ve
şu üç soruya cevap arar:

| Soru | Örnek |
| --- | --- |
| **Kod, belgede vaat ettiği şeyi yapıyor mu?** | Docstring "boş liste için 0.0 döner" diyor ama fonksiyon çöküyor |
| **Beklenmedik girdilere dayanıklı mı?** | Sıfır, boş liste, uç değerler, çok uzun metin |
| **Güvenlik açığı var mı?** | SQL injection, komut enjeksiyonu, path traversal, güvensiz `eval` |

**Durum (30 Kasım 2026, ara değerlendirme):** Aşama 1 tamamlandı, Aşama 2'nin 5 adımından 3'ü
bitti. Araç şu an fonksiyonları analiz edebiliyor ve iki tür test üretebiliyor; ilk gerçek
hatalarını da buldu.

![İlerleme durumu](docs/images/ilerleme.png)

---

## İçindekiler

1. [Neden böyle bir araç?](#1-neden-böyle-bir-araç)
2. [Nasıl çalışıyor?](#2-nasıl-çalışıyor)
3. [Elde edilen sonuçlar](#3-elde-edilen-sonuçlar)
4. [Benchmark: aracı neyle ölçüyoruz?](#4-benchmark-aracı-neyle-ölçüyoruz)
5. [Kalite güvencesi](#5-kalite-güvencesi)
6. [Kurulum ve kullanım](#6-kurulum-ve-kullanım)
7. [Proje yapısı](#7-proje-yapısı)
8. [Yol haritası](#8-yol-haritası)
9. [Dokümanlar](#9-dokümanlar)

---

## 1. Neden böyle bir araç?

Mevcut otomatik test üreticileri (örneğin Python için **Pynguin**) kodu çok iyi
*çalıştırıyor*, ama kodun *doğru* çalışıp çalışmadığına karar veremiyor. Çünkü "doğru cevap"
olarak kodun **şu anki davranışını** kabul ediyorlar. Kod hatalıysa, hatalı davranışı da doğru
sanıyorlar.

Bunu kendi deneyimizle gösterdik. Pynguin'i, içine bilerek hata yerleştirdiğimiz
fonksiyonlar üzerinde çalıştırdık:

| Pynguin'in yaptığı | Sonuç |
| --- | --- |
| 4 modül için 13 test üretti | Kodun büyük kısmını çalıştırdı |
| `percent_change` fonksiyonunun **hatalı** sonucunu "beklenen değer" olarak teste yazdı | Hatayı düzelten birine "bir şeyi bozdun" diyecek |
| 5 saklı hatadan **hiçbirini** raporlamadı | Docstring'deki vaatlere hiç bakmadı |

Ayrıntılar: [docs/baseline/pynguin_trial.md](docs/baseline/pynguin_trial.md)

**`atg`'nin farkı:** Doğru cevabı kodun kendisinden değil, **dokümantasyondan** türetir. Bu,
yazılım testi literatüründe "oracle problemi" olarak bilinen sorunun (Barr ve diğerleri, 2015)
pratik bir çözüm denemesidir. Literatür taraması:
[docs/literature_review.md](docs/literature_review.md)

---

## 2. Nasıl çalışıyor?

Araç bir boru hattı (pipeline) şeklinde çalışır. Her aşama ayrı bir modüldür ve ayrı ayrı
test edilir. Mavi kutular hazır, gri kesikli kutular sıradaki adımlardır.

```mermaid
flowchart LR
    A["Hedef kod<br/>.py dosyası"] --> B["<b>Analyzer</b><br/>kodu okur,<br/>çalıştırmaz"]
    B --> C["<b>Spec üreticisi</b><br/>docstring<br/>örneklerinden test"]
    B --> D["<b>Dayanıklılık üreticisi</b><br/>Hypothesis ile<br/>yüzlerce girdi"]
    B -.-> E["Güvenlik testleri<br/>Aşama 3"]
    C --> F["Runner<br/>kum havuzunda<br/>çalıştırma"]
    D --> F
    E -.-> F
    F -.-> G["Rapor<br/>bulgular ve<br/>ölçümler"]

    classDef done fill:#257de0,color:#ffffff,stroke:#1a5fae
    classDef todo fill:#f4f4f4,color:#666666,stroke:#b3b3b3,stroke-dasharray:4 3
    classDef input fill:#ffffff,color:#191919,stroke:#b3b3b3
    class B,C,D done
    class E,F,G todo
    class A input
```

### 2.1 Analyzer: kodu çalıştırmadan okumak

Analyzer, Python'un `ast` modülüyle dosyayı **metin olarak** okur ve her fonksiyonun
parametrelerini, tiplerini, docstring'ini ve docstring içindeki `>>>` örneklerini çıkarır.
Kod hiç çalıştırılmaz; bu önemli, çünkü test edilen kod hatalı ya da tehlikeli olabilir.

![atg analyze çıktısı](docs/images/terminal_analyze.png)

### 2.2 Spec üreticisi: docstring örneklerini teste çevirmek

Docstring'deki her örnek, okunabilir bir pytest testine dönüşür. Örneğin şu docstring:

```python
def clamp(value: int, low: int, high: int) -> int:
    """Limit ``value`` to the closed range [low, high].

    >>> clamp(-3, 0, 10)
    0
    """
```

şu testi üretir:

```python
def test_clamp_example_1() -> None:
    # >>> clamp(-3, 0, 10)
    # 0
    actual = clamp(-3, 0, 10)
    assert actual == 0
```

| Docstring'deki örnek | Üretilen kontrol |
| --- | --- |
| Bir değer bekleniyor (`4`, `'ab'`, `[1, 2]`) | `assert actual == 4` |
| `True` / `False` / `None` | `assert actual is True` |
| Hata bekleniyor (`ValueError: ...`) | Hata türü ve mesajı kontrol edilir |
| Atama veya çıktısız çağrı (`x = 5`, `reset(x)`) | Sonraki testlerde hazırlık adımı olarak tekrarlanır |
| Desteklenmeyen örnek | Atlanır ve **sebebiyle birlikte raporlanır** |

### 2.3 Dayanıklılık üreticisi: Hypothesis ile yüzlerce girdi

Tip ipuçlarından otomatik girdiler üretilir (`int` için tam sayılar, `list[float]` için
ondalık sayı listeleri vb.) ve fonksiyon 200 farklı girdiyle çağrılır. Doğru cevabı bilmeden
kontrol edilebilen iki şeye bakılır:

```mermaid
flowchart TD
    G["Hypothesis bir girdi üretir<br/>ör. values=[]"] --> R{"Fonksiyon<br/>ne yaptı?"}
    R -->|"Değer döndürdü"| T{"Dönüş tipi<br/>doğru mu?"}
    R -->|"Hata fırlattı"| D{"Bu hata türü<br/>docstring'de<br/>yazıyor mu?"}
    T -->|"Evet"| OK1["Geçti"]
    T -->|"Hayır"| BUG1["Bulgu:<br/>yanlış dönüş tipi"]
    D -->|"Evet<br/>ör. ValueError"| OK2["Geçti"]
    D -->|"Hayır<br/>ör. ZeroDivisionError"| BUG2["Bulgu:<br/>belgelenmemiş hata"]

    classDef neutral fill:#ffffff,color:#191919,stroke:#b3b3b3
    classDef ok fill:#e8f2fd,color:#191919,stroke:#257de0
    classDef bug fill:#257de0,color:#ffffff,stroke:#1a5fae
    class G,R,T,D neutral
    class OK1,OK2 ok
    class BUG1,BUG2 bug
```

Bir hata bulunduğunda Hypothesis onu **en küçük haline** indirger. Uzun ve anlaşılmaz bir
girdi yerine `values=[]` gibi tek bakışta anlaşılan bir örnek raporlanır.

---

## 3. Elde edilen sonuçlar

![Hypothesis'in bulduğu hatalı girdiler](docs/images/terminal_hypothesis.png)

Benchmark'taki 7 saklı mantık hatasına karşı üç yöntemi karşılaştırdık:

![Hata tespiti karşılaştırması](docs/images/hata_tespiti.png)

| Bulgu | Açıklama |
| --- | --- |
| **`percent_change(old=1.0, new=0.0)`** | Fonksiyon `old` yerine `new` ile bölüyor; `new=0` olunca sıfıra bölme hatası veriyor |
| **`average(values=[])`** | Docstring boş liste için `0.0` vaat ediyor, fonksiyon ise çöküyor |
| **Yanlış alarm: 0** | Hataları düzeltilmiş kodda 14 dayanıklılık testinin hepsi geçiyor |

**Önemli gözlemler**

- **Sadece docstring örneklerine bakmak hiçbir hatayı bulmuyor.** Hatalar bilerek docstring
  örneklerinin göremeyeceği yerlere saklandı. Bu, otomatik girdi üretiminin neden gerekli
  olduğunu gösteriyor.
- **Çöken hatalar bulundu, yanlış değer döndürenler henüz bulunmadı.** `is_adult(18)` gibi
  hatalar çökmüyor, sadece yanlış cevap veriyor. Bunları yakalamak için docstring'deki
  kuralları ("18 veya üzeri") anlayan özellik testleri gerekiyor. Bu, Aşama 3'ün konusu.
- **Doğru kodda sessiz kalmak, hatayı bulmak kadar önemli.** Sürekli yanlış alarm veren bir
  araca kimse güvenmez.

---

## 4. Benchmark: aracı neyle ölçüyoruz?

Aracın başarısını sayıyla ölçebilmek için **doğru cevabını önceden bildiğimiz** 20
fonksiyonluk bir benchmark hazırladık. Bazı fonksiyonlar doğru, bazılarına bilerek mantık
hatası, bazılarına güvenlik açığı yerleştirildi.

![Benchmark içeriği](docs/images/benchmark.png)

Benchmark'taki her iddia, her `pytest` çalıştırmasında bir testle **kanıtlanıyor**:

| Tür | Kalıcı testin kanıtladığı |
| --- | --- |
| Doğru | Docstring örneklerinin hepsi geçiyor |
| Mantık hatası | Düzeltilmiş sürüm karşı örnekte doğru cevabı veriyor, hatalı sürüm vermiyor (ya da çöküyor) |
| Güvenlik açığı | Zararsız bir saldırı gerçekten çalışıyor; Bandit'in yakalaması gereken açıkları yakaladığı da doğrulanıyor |

Bunlara ek olarak tek seferlik iki kontrol yapıldı: doğru fonksiyonlardan üçü (`is_leap_year`,
`word_count`, `median`) binlerce girdide Python'un standart kütüphanesiyle karşılaştırıldı ve
açıkların düzeltilmiş halleri aynı saldırılara karşı denendi.

Cevap anahtarı (`benchmark/answer_key.json`) ve düzeltilmiş sürümler (`benchmark/reference/`)
araca **asla gösterilmez**; sadece değerlendirmede kullanılır, tıpkı bir sınavın cevap
anahtarı gibi.

> **Uyarı:** `benchmark/functions/` klasöründeki kod **bilerek hatalı ve güvensizdir**.
> Gerçek projelere kopyalanmamalıdır.

---

## 5. Kalite güvencesi

Projenin kendi kodu da sıkı biçimde test ediliyor:

![Test paketi](docs/images/testler.png)

| Araç | Ne yapıyor |
| --- | --- |
| **pytest** + coverage | 169 test, kod kapsamı %100 |
| **ruff** | Kod hatalarını ve stil sorunlarını yakalar |
| **mypy** (katı mod) | Tip hatalarını kod çalışmadan bulur |
| **bandit** | Aracın kendi kodunda güvenlik taraması yapar |
| **pre-commit** | Her commit öncesi ruff + mypy, her push öncesi testleri otomatik çalıştırır |

Testlerin gerçekten işe yaradığından emin olmak için üç ana modüle (analyzer, spec ve
dayanıklılık üreticileri) **bilerek hata ekleyip** testlerin bunları yakaladığını doğruladık;
bu, mutation testing'in elle yapılmış bir halidir. Testler ayrıca dayanıklılık üreticisinde
gerçek bir hatayı yakaladı, spec üreticisindeki bir tasarım hatası da testler yazılırken
fark edildi. Ayrıntılar [geliştirme günlüğünde](docs/dev_log.md).

---

## 6. Kurulum ve kullanım

### Gereksinimler

- Python **3.11 veya üzeri** (3.11 ve 3.13 ile test edildi)
- Git
- VS Code (önerilir; ayarlar ve eklenti önerileri projede hazır)

### Kurulum (Windows, PowerShell)

Projeyi OneDrive gibi senkronize edilen klasörlerin **dışına**, örneğin `C:\dev` klasörüne
indirin. Komut İstemi'ni değil **PowerShell**'i kullanın (satırın başında `PS` yazmalı).

```powershell
mkdir C:\dev -Force
cd C:\dev
git clone https://github.com/muhammedabdullahdenir/auto-test-gen.git
cd auto-test-gen
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
atg doctor
pytest
```

`atg doctor` **"All required checks passed."** ile bitmeli, `pytest` ise tüm testlerin
geçtiğini göstermeli.

<details>
<summary>macOS / Linux kurulumu ve sık karşılaşılan sorunlar</summary>

```bash
git clone https://github.com/muhammedabdullahdenir/auto-test-gen.git
cd auto-test-gen
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,mutation]"
atg doctor
pytest
```

| Sorun | Çözüm |
| --- | --- |
| `atg` veya `pytest` tanınmıyor | Sanal ortam etkin değil. `.\.venv\Scripts\Activate.ps1` çalıştırın; satır `(.venv)` ile başlamalı |
| PowerShell betik çalıştırmayı reddediyor | Bir kez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` çalıştırın |
| Klasör taşındıktan sonra komutlar bozuldu | `.venv` kendi konumunu kaydeder. `.venv` klasörünü silip kurulumu tekrarlayın |
| VS Code dosyaları göstermiyor | **File → Open Folder** ile üst klasörü değil, `auto-test-gen` klasörünün kendisini açın |

</details>

### Komutlar

| Ne yapmak istiyorsunuz? | Komut |
| --- | --- |
| Ortamı kontrol et | `atg doctor` |
| Bir dosyanın analizini gör | `atg analyze benchmark/functions/math_utils.py` |
| Aynı analizi JSON olarak al | `atg analyze --json benchmark/functions` |
| Spec ve dayanıklılık testlerini üret | `atg generate benchmark/functions --out out/generated` |
| Projenin kendi testlerini çalıştır | `pytest` |
| Görselleri yeniden üret | `pip install -e ".[docs]"` ve `python scripts/make_figures.py` |

> `atg generate` sadece test dosyalarını yazar, hedef kodu çalıştırmaz. Üretilen testleri
> çalıştırmak hedef kodu çalıştırmak demektir; bunu yalnızca güvendiğiniz kod için yapın.
> Kum havuzunda güvenli çalıştırma, sıradaki adımda `atg run` ile gelecek.

---

## 7. Proje yapısı

```
auto-test-gen/
├── src/atg/                    aracın kendisi
│   ├── analyzer.py             kodu çalıştırmadan okur (ast)
│   ├── generators/
│   │   ├── spec.py             docstring örneklerinden test üretir
│   │   └── robustness.py       tip ipuçlarından Hypothesis testleri üretir
│   ├── benchmark.py            cevap anahtarını okur ve doğrular
│   ├── doctor.py               ortam kontrolü
│   └── cli.py                  atg komutları
├── tests/                      projenin kendi testleri (169 test)
├── benchmark/
│   ├── functions/              hedef fonksiyonlar (doğru, hatalı, güvensiz)
│   ├── reference/              hataların düzeltilmiş halleri (araca gösterilmez)
│   └── answer_key.json         doğru cevaplar (araca gösterilmez)
├── docs/                       dokümanlar ve görseller
├── scripts/make_figures.py     görselleri gerçek verilerden üretir
└── pyproject.toml              tüm ayarlar tek dosyada
```

---

## 8. Yol haritası

Proje, her biri net bir bitiş kriterine sahip dört aşamada ilerliyor.

```mermaid
flowchart LR
    P1["<b>Aşama 1: Temel</b><br/>iskelet, benchmark,<br/>Pynguin denemesi,<br/>literatür"]
    P2["<b>Aşama 2: Çalışan ilk sürüm</b><br/>analyzer ✓ spec ✓<br/>dayanıklılık ✓<br/>runner, atg run"]
    P3["<b>Aşama 3: Derinlik</b><br/>güvenlik testleri,<br/>docstring kuralları,<br/>mutation testing, LLM"]
    P4["<b>Aşama 4: Değerlendirme</b><br/>Pynguin karşılaştırması,<br/>ölçümler, rapor"]
    P1 --> P2 --> P3 --> P4

    classDef done fill:#257de0,color:#ffffff,stroke:#1a5fae
    classDef doing fill:#e8f2fd,color:#191919,stroke:#257de0,stroke-width:2px
    classDef todo fill:#f4f4f4,color:#666666,stroke:#b3b3b3,stroke-dasharray:4 3
    class P1 done
    class P2 doing
    class P3,P4 todo
```

| Sıradaki adım | Ne getirecek |
| --- | --- |
| **Runner** (kum havuzu) | Testleri ayrı süreçte, zaman sınırıyla ve geçici klasörde güvenle çalıştırma |
| **`atg run`** | Analiz, üretim, çalıştırma ve raporu tek komutla yapma |
| **Docstring kuralları** | "18 veya üzeri", "asla `max_len`'den uzun değil" gibi kuralları test etme |
| **Güvenlik testleri** | Injection, path traversal, `eval` ve kaynak tüketimi açıklarını yakalama |
| **Değerlendirme** | Kod kapsamı, mutation skoru, bulunan hata sayısı ve yanlış alarm oranıyla Pynguin karşılaştırması |

---

## 9. Dokümanlar

| Doküman | İçerik |
| --- | --- |
| [docs/README.md](docs/README.md) | Tüm dokümanların dizini |
| [docs/decisions.md](docs/decisions.md) | Teknik kararlar ve gerekçeleri (D1–D15) |
| [docs/dev_log.md](docs/dev_log.md) | Günlük geliştirme kaydı |
| [docs/literature_review.md](docs/literature_review.md) | 9 kaynaklı literatür taraması (Türkçe) |
| [docs/baseline/pynguin_trial.md](docs/baseline/pynguin_trial.md) | Pynguin deneyi ve sonuçları |
| [README.en.md](README.en.md) | İngilizce teknik README |

---

<sub>Görsellerdeki tüm sayılar `scripts/make_figures.py` ile projenin gerçek verilerinden
üretilmiştir: benchmark cevap anahtarı okunur, üretilen testler çalıştırılır, test paketi
sayılır. Elle girilen tek veri Pynguin sonuçlarıdır (ayrı bir ortamda çalıştırıldığı için),
kaynağı [docs/baseline/pynguin_trial.md](docs/baseline/pynguin_trial.md).</sub>
