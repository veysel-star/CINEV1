# Cine v1 — Test Kapısı (Geçiş Kriterleri)

## FAZ 0 → FAZ 1 (Başlamadan önce)
- [ ] Repo git init + main branch
- [ ] PROJE_KILAVUZU.md repo kökünde
- [ ] DURUM.json repo kökünde ve okunabilir
- [ ] schema/ altında project + metadata şemaları var
- [ ] logs/ cinev1.log yazılabiliyor
- [ ] tools/ altında en az "dummy" cli çalışıyor (hello/status)

## FAZ 1 → FAZ 2
- [ ] projects/<name>/plan/scenes.json var
- [ ] projects/<name>/plan/shotlist.json var
- [ ] projects/<name>/plan/timeline.json var
- [ ] Her shot için metadata alanları boş değil (ID, duration, camera_preset, motion_preset, lighting_preset)

## FAZ 2 → FAZ 3
- [ ] assets/ altında character + environment tanımları var
- [ ] Her shot input.json ilgili asset’leri referanslıyor

## FAZ 3 (Render + QC)
Her shot için:
- [ ] outputs/v0001/frames/ üretildi
- [ ] outputs/v0001/preview.mp4 üretildi
- [ ] outputs/v0001/qc.json üretildi
- [ ] v0001 değişmedi (değiştiyse v0002)

## v1 “Bitti” sayılması için
- [ ] En az 3 shot tamamlandı (render+qc)
- [ ] DURUM.json güncel
- [ ] Git diff ile değişiklikler izlenebilir
