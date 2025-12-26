# Cine v1 — Proje Kılavuzu (Tek Kaynak Gerçek)

## Amaç (v1)
Plan → Asset → Render → QC hattını tek bir projede uçtan uca çalıştırmak.
v1 hedefi: "çalışan iskelet + tekrarlanabilir üretim".

## v1 Dışı (bilinçli olarak yok)
- Film Learning Engine (M26)
- Adaptive Director (M30)
- Self-Improver (M31)
- Story Archiver (M32)
- Multi-Platform Exporter (M35)
- Final Master immutability (M36)
- Physics (M16), Stabilization (M14), gelişmiş Compositing/Post, Auto Grading (M19), Lip-sync

## Tek Kaynak Gerçek
Aşağıdakiler dışındaki hiçbir dosya "otorite" değildir:
- DURUM.json (anlık gerçek durum)
- schema/project.schema.json ve schema/metadata.schema.json (format otoritesi)
- projects/<name>/plan/* (plan otoritesi)
- projects/<name>/shots/*/outputs/vXXXX (çıktı otoritesi)

## İş Akışı (v1)
1) FAZ 0: Repo + schema + logging + versioning + scheduler hazır
2) FAZ 1: plan üret (scenes → shotlist → timeline) + metadata zorunlu
3) FAZ 2: asset tanımlarını yaz (character/environment/props)
4) FAZ 3: shot bazlı render al (preset kamera/motion/lighting) → outputs/vXXXX kilitle
5) QC: qc.json üret + manuel checklist tamamla

## Çıktı Kilitleme (Version Controller)
Her render çıktısı:
projects/<name>/shots/SH###/outputs/v0001/...
Bir kez üretildi mi v0001 değişmez. Değişecekse v0002.

## Minimal Modül Haritası (v1)
FAZ 0: M01-05, M06, M34 + (schema, registry, scheduler, cache)
FAZ 1: M08, M09, M10, M33
FAZ 2: M11, M12 (+ops props)
FAZ 3: M13, M15, M17, M18, M20
FAZ 4: (ops) M21, M23, M24, M25

## Başarı Kriteri (v1 “bitti” sayılması için)
- Tek bir projede en az 3 shot
- Her shot için: plan dosyaları + asset referansı + render çıktısı (frames + preview) + qc.json
- DURUM.json güncel ve tutarlı
- Git diff ile neyin değiştiği izlenebilir
