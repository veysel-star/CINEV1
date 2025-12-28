# CINEV1 PIPELINE RULES
(Tek Kaynak Gerçek + Değişmez Kurallar)

Bu doküman CINEV1 için **nasıl çalışılacağını** tanımlar.
Buradaki kurallar ihlal edilirse çıktı “geçersiz” kabul edilir.

---

## 1. AMAÇ (v1)

CINEV1’in amacı:
Plan → Shot → Output → QC → Release hattının
**tekrar edilebilir, izlenebilir ve kilitli** şekilde çalışmasıdır.

Kalite hedefi yoktur.
Stil hedefi yoktur.
Sadece **çalışan ve kapanan pipeline** hedeflenir.

---

## 2. v1 DIŞI (BİLİNÇLİ OLARAK YOK)

Aşağıdakiler v1 kapsamında **YOKTUR**:

- Öğrenen sistemler
- Otomatik iyileştirme
- Hikâye motoru
- Fizik / ileri compositing
- Stabilization / auto grading
- Final master değişmezliği (immutability)

Bunlar **bilerek** yoktur.
Eksik değil, kapalıdır.

---

## 3. TEK KAYNAK GERÇEK (SSOT)

Aşağıdaki dosyalar dışında hiçbir şey “otorite” değildir:

- `DURUM.json` → aktif proje + faz + milestone
- `schema/*.json` → format otoritesi
- `projects/<project>/plan/*` → niyet
- `projects/<project>/shots/*/outputs/vXXXX` → gerçek çıktı
- `qc.json` → kabul / red

Başka hiçbir dosya “gerçek” sayılmaz.

---

## 4. FAZ MODELİ (DEĞİŞMEZ)

FAZ sırası **atlanamaz**:

FAZ_0 → altyapı  
FAZ_1 → plan  
FAZ_2 → brief  
FAZ_3 → shot üretimi  
FAZ_4 → mastering  
FAZ_5 → project_ready  

Bir FAZ bitmeden diğeri **resmen başlamış sayılmaz**.

---

## 5. SHOT KURALLARI

- Her shot = `SH###`
- Her shot **tek başına kapanabilir** olmalı
- Her shot en az bir `outputs/v0001` içerir
- Değişiklik = yeni versiyon (`v0002`)

Silme yok.
Üzerine yazma yok.

---

## 6. OUTPUT & VERSIONING

- `outputs/v0001` oluşturulduktan sonra **dokunulmaz**
- Yeni deneme = `v0002`
- QC `fixed` değilse finalize edilemez
- Finalize edilmiş output geri açılmaz

---

## 7. MASTER KURALI

MASTER:

- Shot çıktısından türetilir
- Süre uzatma (loop) **MASTER aşamasında yapılır**
- MASTER = teslim edilebilir ama **kaynak değildir**

Kaynak her zaman shot output’tur.

---

## 8. PROJECT RELEASE KURALI

PROJECT release:

- Sadece RELEASE edilmiş shot’lardan oluşur
- Zip + SHA256 zorunludur
- Manifest olmadan release geçersizdir

---

## 9. GIT DİSİPLİNİ

- Her FAZ geçişi commit ister
- State değişimi commitsiz olmaz
- “Sonra eklerim” yok

Git geçmişi pipeline günlüğüdür.

---

## 10. BAŞARI KRİTERİ (v1)

CINEV1 “bitti” sayılması için:

- En az **3 ayrı demo proje**
- Her projede:
  - Plan
  - En az 1 shot
  - Output + QC
  - MASTER
  - PROJECT release
- `DURUM.json` tutarlı

Bundan fazlası v2 konusudur.
