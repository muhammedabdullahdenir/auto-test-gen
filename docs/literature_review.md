# Literatür taraması

Hazırlanma tarihi: 30 Kasım 2026. Bu doküman final raporundaki "İlgili Çalışmalar"
bölümü için hazırlanmıştır. Her kaynağın künyesi yayının kendi sayfasından ya da
güvenilir bir kütüphane kaydından kontrol edilmiştir (bağlantılar en sondadır).
Makale adları ve yerleşik teknik terimler İngilizce bırakılmıştır.

Taranan dokuz çalışma beş başlıkta toplanıyor: arama tabanlı test üretimi,
özellik tabanlı test, oracle problemi, mutation testing ve LLM ile test üretimi.
Ortak sonuç şu: mevcut araçlar kodu çok iyi *çalıştırıyor*, ama kodun *doğru*
çalışıp çalışmadığına karar vermekte zorlanıyor. `atg` bu boşluğa odaklanıyor.

## 1. Arama tabanlı test üretimi

### [1] Fraser ve Arcuri (2011): EvoSuite

**Künye:** G. Fraser, A. Arcuri. "EvoSuite: Automatic Test Suite Generation for
Object-Oriented Software." *ESEC/FSE 2011*, ACM, s. 416–419.
DOI: 10.1145/2025113.2025179

**Özet:** Java sınıfları için birim testlerini genetik algoritmayla otomatik üreten
aracı tanıtır. Testler, kod kapsamını en üst düzeye çıkaracak şekilde evrimleştirilir.
Python için yazılan Pynguin, bu çalışmanın yaklaşımını temel alır.

**Projemizle ilişkisi:** Arama tabanlı test üretiminin ana referansıdır. Raporda,
karşılaştırma aracımız Pynguin'in dayandığı yaklaşımı tanıtmak için kullanılır.

### [2] Lukasczyk ve Fraser (2022): Pynguin

**Künye:** S. Lukasczyk, G. Fraser. "Pynguin: Automated Unit Test Generation for
Python." *Proceedings of the 44th International Conference on Software Engineering:
Companion Proceedings (ICSE 2022, Demonstrations)*, s. 168–172.
DOI: 10.1145/3510454.3516829

**Özet:** Python için genişletilebilir bir test üretim çerçevesi sunar. Yazarların
ifadesiyle araç, yüksek kod kapsamına sahip *regresyon* testleri üretir. Statik tipli
diller için çok sayıda araç varken, dinamik tipli ve hızla yaygınlaşan Python için
böyle bir araca ihtiyaç olduğunu vurgular.

**Projemizle ilişkisi:** 4. aşamadaki karşılaştırma aracımızdır. Kendi denememiz
(`docs/baseline/pynguin_trial.md`) aracın "regresyon testi" yaklaşımını doğruladı:
Pynguin, kodun o anki davranışını doğru kabul ediyor ve docstring'deki vaatleri
kontrol etmiyor.

### [3] Lukasczyk, Kroiß ve Fraser (2023): Python için deneysel çalışma

**Künye:** S. Lukasczyk, F. Kroiß, G. Fraser. "An Empirical Study of Automated Unit
Test Generation for Python." *Empirical Software Engineering*, 28(2), makale 36, 2023.
DOI: 10.1007/s10664-022-10248-w

**Özet:** Pynguin'i 20 projeden 163 modül üzerinde değerlendirir. En yüksek dal
kapsamını DynaMOSA algoritması verir (medyan %80,7). Algoritmalar arasındaki farklar
küçüktür ve rastgele üretim en kötü sonucu verir. Tip ipuçları kapsamı ortalama
yaklaşık %2,2–4,3 artırır, ama yanlış veya eksik tip bilgisi üreticiyi yanıltabilir.
Üretilen assertion'ların kalitesini mutation skoruyla ölçer ve bu kalitenin
iyileştirilmeye açık olduğunu belirtir.

**Projemizle ilişkisi:** İki noktada doğrudan işe yarar. Birincisi, tip ipuçlarının
test üretimine katkısı, bizim Hypothesis stratejilerini tip ipuçlarından üretme
kararımızı destekler. İkincisi, assertion kalitesini mutation skoruyla ölçme yöntemi,
bizim değerlendirme planımızla aynıdır.

## 2. Özellik tabanlı test (property-based testing)

### [4] Claessen ve Hughes (2000): QuickCheck

**Künye:** K. Claessen, J. Hughes. "QuickCheck: A Lightweight Tool for Random Testing
of Haskell Programs." *Proceedings of the Fifth ACM SIGPLAN International Conference
on Functional Programming (ICFP '00)*, ACM, s. 268–279. DOI: 10.1145/351240.351266

**Özet:** Özellik tabanlı testin kurucu çalışmasıdır. Programcı tek tek örnekler
yerine "her girdi için doğru olması gereken" özellikler yazar; araç bu özellikleri
rastgele üretilen girdilerle dener. Çalışma, hataların programlarda olduğu kadar
özelliklerde ve girdi üreticilerinde de bulunabildiğini gözlemler.

**Projemizle ilişkisi:** Dayanıklılık testlerimizin kavramsal temelidir. "Sonuç asla
`max_len`'den uzun olmaz" gibi docstring'de yazan kurallar tam olarak bu anlamda birer
özelliktir.

### [5] MacIver, Hatfield-Dodds ve diğerleri (2019): Hypothesis

**Künye:** D. R. MacIver, Z. Hatfield-Dodds ve diğer katkıcılar. "Hypothesis: A New
Approach to Property-Based Testing." *Journal of Open Source Software*, 4(43), 1891,
2019. DOI: 10.21105/joss.01891

**Özet:** Python için özellik tabanlı test kütüphanesini tanıtır. Yeniliği, tüm test
girdileri için tek ve evrensel bir gösterim kullanmasıdır. Bu sayede girdi üretimi
de, başarısız bir girdinin en küçük haline indirgenmesi (shrinking) de kullanıcının
özel kod yazmasına gerek kalmadan otomatik çalışır.

**Projemizle ilişkisi:** Dayanıklılık üreticimizin üzerine kurulacağı kütüphanedir.
Otomatik küçültme özelliği önemlidir: raporumuz bir hatayı gösterirken uzun ve
anlaşılmaz bir girdi yerine en küçük karşı örneği verebilir.

## 3. Oracle problemi

### [6] Barr, Harman, McMinn, Shahbaz ve Yoo (2015)

**Künye:** E. T. Barr, M. Harman, P. McMinn, M. Shahbaz, S. Yoo. "The Oracle Problem
in Software Testing: A Survey." *IEEE Transactions on Software Engineering*, 41(5),
s. 507–525, 2015. DOI: 10.1109/TSE.2014.2372785

**Özet:** Bir testin sonucunun doğru olup olmadığına nasıl karar verileceği
sorusunu (oracle problemi) kapsamlı biçimde inceler ve oracle'ları dört gruba ayırır:

| Tür | Anlamı |
| --- | --- |
| Belirtilmiş (specified) | Formal spesifikasyon, sözleşme, assertion veya model |
| Türetilmiş (derived) | Önceki sürümler, bağımsız gerçekleştirimler, metamorfik ilişkiler, dokümantasyon |
| Örtük (implicit) | Çökme, kilitlenme, bellek sızıntısı gibi bilgi gerektirmeyen hatalar |
| İnsan (human) | Otomatik oracle yoksa insan emeğini azaltmaya yönelik yöntemler |

**Projemizle ilişkisi:** Projemizin ana zorluğunu adlandıran çalışmadır. Planımızdaki
oracle sıralaması bu sınıflandırmaya doğrudan oturuyor: docstring örnekleri ve
dokümanda yazan kurallar *türetilmiş*, "çökmemeli, takılmamalı" kuralı *örtük*
oracle'dır. Pynguin'in yaklaşımı ise "önceki sürümün davranışı" türünde bir
türetilmiş oracle'dır ve bu yüzden mevcut hataları da doğru kabul eder.

## 4. Mutation testing

### [7] Jia ve Harman (2011)

**Künye:** Y. Jia, M. Harman. "An Analysis and Survey of the Development of Mutation
Testing." *IEEE Transactions on Software Engineering*, 37(5), s. 649–678, 2011.
DOI: 10.1109/TSE.2010.62

**Özet:** Mutation testing alanının kapsamlı bir taramasıdır. Programa küçük
sözdizimsel değişiklikler (mutant) eklenir; testler bir mutantta farklı sonuç
verirse o mutant "öldürülmüş" sayılır. Mutation skoru, öldürülen mutantların eşdeğer
olmayan mutantlara oranıdır. Yöntem iki varsayıma dayanır: programcılar doğruya yakın
kod yazar (competent programmer) ve basit hataları yakalayan testler karmaşık
hataların büyük kısmını da yakalar (coupling effect). Ana sorunlar, davranışı
değiştirmeyen eşdeğer mutantlar (raporlanan oran %10–40) ve yüksek hesaplama
maliyetidir.

**Projemizle ilişkisi:** Değerlendirmemizdeki en güçlü ölçütün (mutation skoru)
dayanağıdır. Eşdeğer mutant sorunu, raporda %100 mutation skoru beklenmemesi
gerektiğini açıklamak için kullanılır.

## 5. Büyük dil modelleri (LLM) ile test üretimi

### [8] Lemieux, Inala, Lahiri ve Sen (2023): CodaMosa

**Künye:** C. Lemieux, J. P. Inala, S. K. Lahiri, S. Sen. "CodaMosa: Escaping
Coverage Plateaus in Test Generation with Pre-trained Large Language Models."
*45th International Conference on Software Engineering (ICSE 2023)*.
Bağlantı: [Microsoft Research](https://www.microsoft.com/en-us/research/?p=925401)

**Özet:** Arama tabanlı test üretimi bir noktadan sonra kapsamı artıramaz hale
gelir. CodaMosa bu durumda bir LLM'den (Codex), az kapsanan fonksiyonlar için örnek
testler ister ve aramayı bu örneklerle sürdürür. 486 benchmark üzerinde hem yalnız
arama tabanlı hem de yalnız LLM tabanlı yaklaşımlardan anlamlı ölçüde daha yüksek
kapsam elde eder. Araç, Pynguin'in üzerine kurulmuştur ve Python'u hedefler.

**Projemizle ilişkisi:** LLM'i klasik bir test üreticisinin *yardımcısı* olarak
kullanmanın işe yaradığını gösterir. Bizim kararımız (D9) da bu yönde: LLM isteğe
bağlı bir destek, araç onsuz da tam çalışıyor.

### [9] Schäfer, Nadi, Eghbali ve Tip (2024): TestPilot

**Künye:** M. Schäfer, S. Nadi, A. Eghbali, F. Tip. "An Empirical Evaluation of Using
Large Language Models for Automated Unit Test Generation." *IEEE Transactions on
Software Engineering*, 50(1), s. 85–105, 2024. DOI: 10.1109/TSE.2023.3334955

**Özet:** Ek eğitim gerektirmeden LLM ile birim testi üreten TestPilot aracını
JavaScript üzerinde değerlendirir. İstemde test edilen fonksiyonun imzası ve kodunun
yanında **dokümantasyondan çıkarılan kullanım örnekleri** de verilir; başarısız
testler hata mesajıyla birlikte modele geri gönderilir. 25 npm paketindeki 1.684
fonksiyonda medyan %70,2 satır ve %52,8 dal kapsamına ulaşır. Karşılaştırılan klasik
araç Nessie %51,3 ve %25,6'da kalır.

**Projemizle ilişkisi:** Dokümantasyondaki örnekleri test üretimine katmanın
etkili olduğunu gösterir; bu, docstring örneklerini birincil oracle olarak kullanma
kararımızı destekler. LLM desteğini eklediğimizde istem tasarımında bu çalışmayı
örnek alabiliriz.

## Projemizin bu çalışmalar arasındaki yeri

| Çalışma | Girdi üretimi | Doğru cevabı nereden biliyor? | Güvenlik |
| --- | --- | --- | --- |
| EvoSuite, Pynguin | Arama tabanlı | Kodun mevcut davranışı (regresyon) | Yok |
| QuickCheck, Hypothesis | Rastgele, özellik tabanlı | Programcının elle yazdığı özellikler | Yok |
| CodaMosa | Arama + LLM | Kodun mevcut davranışı | Yok |
| TestPilot | LLM | LLM'in yazdığı assertion'lar | Yok |
| **atg (bu proje)** | Hypothesis + docstring + LLM (isteğe bağlı) | **Docstring örnekleri ve dokümanda yazan kurallar**, ayrıca çökme ve zaman aşımı | **Var**: injection, path traversal, `eval`, kaynak tüketimi |

Özetle `atg`'nin katkısı üç noktada:

1. Doğru cevabı kodun mevcut davranışından değil, **dokümantasyondan türetmesi**.
   Böylece "kodun yaptığı" ile "yapması gereken" arasındaki fark yakalanabilir.
2. Hypothesis'in özelliklerini programcı elle yazmak yerine, özellikleri docstring'den
   ve tip ipuçlarından **otomatik çıkarması**.
3. Doğruluk ve dayanıklılık testlerini **güvenlik testleriyle** aynı araçta
   birleştirmesi.

## Kaynakların doğrulandığı sayfalar

- [1] [Kütüphane kaydı (BibTeX)](https://bibtex.github.io/ESEC-FSE-2011-FraserA.html), [Simula yayın sayfası](https://www.simula.no/research/evosuite-automatic-test-suite-generation-object-oriented-software)
- [2] [ICSE 2022 program sayfası](https://conf.researchr.org/details/icse-2022/icse-2022-demo---demonstrations/4/Pynguin-Automated-Unit-Test-Generation-for-Python), [Pynguin dokümantasyonu (künye)](https://pynguin.readthedocs.io/en/latest/user/intro.html)
- [3] [Springer makale sayfası](https://link.springer.com/10.1007/s10664-022-10248-w), [arXiv](https://arxiv.org/abs/2111.05003v2)
- [4] [Kütüphane kaydı](https://alastairreid.github.io/RelatedWork/papers/claessen:icfp:2000), [researchr kaydı](https://researchr.org/publication/ClaessenH00)
- [5] [JOSS makale sayfası](https://joss.theoj.org/papers/10.21105/joss.01891)
- [6] [Künye kaydı](https://manuscript.isc.ac/Inventory/49/50954.htm), [makale metni](https://web.eecs.umich.edu/~weimerw/2018-481/readings/testoracles.pdf)
- [7] [researchr kaydı (BibTeX)](https://researchr.org/publication/JiaH11-0/bibtex), [makale metni](https://web.eecs.umich.edu/~weimerw/2020-481F/readings/mutation-testing.pdf)
- [8] [Microsoft Research yayın sayfası](https://www.microsoft.com/en-us/research/?p=925401), [kaynak kodu (Pynguin üzerine kurulu)](https://github.com/microsoft/codamosa)
- [9] [arXiv](https://arxiv.org/abs/2302.06527), [IEEE TSE sürümü](https://par.nsf.gov/servlets/purl/10500925)

**Not:** [8] için DOI ve sayfa numaraları güvenilir bir kaynakta doğrulanamadığı için
yazılmadı. Raporu teslim etmeden önce IEEE Xplore'dan tamamlanmalı.
