# D-281 RAPOR — review provenance (harness engeli + saglayici yedegi)

Hedef: korunan-yol review kaydinin GitHub Actions `workflow_run` artifact'inden provenance zinciriyle `ci_gate.py` tarafindan mekanik dogrulanmasi; PR kodu hic calistirilmaz. v7.3: harness engeli (workflow/ci_verify degisimi kaydi gecersiz kilar, regresyon salt-ekleme serbest) ve istege bagli saglayici yedegi (failover + kosu-boyu kapanma).

## Dosya tablosu (satir / sha256-ilk16 / yol) — brief KURULUM duzeltmesi (c0d6ff4) uygulanmis hal; kod dosyalari c45dd15 ile ayni
| satir | sha256 | yol |
|---|---|---|
| 54 | b50b746cadf6662d | .github/workflows/review.yml |
| 111 | d022fb8eebd7b267 | .github/workflows/verify.yml |
| 1469 | e0e9f091395004e5 | scripts/review_runner.py |
| 450 | 7caab025725c8f3f | scripts/review_provenance.py |
| 163 | 7f0c4492564f23ec | scripts/review_closing.py |
| 132 | 3a324ec216c57647 | scripts/review_provider_probe.py |
| 1067 | 59eb2aec7c2d44e1 | scripts/ci_gate.py |
| 88 | 41bfa48d81bb78f4 | scripts/ci_verify.sh |
| 121 | 6bbddf18d78f2d5d | scripts/office_verifier_d281.ps1 |
| 12 | a94c2644bf2317b1 | superagent/00_charter/REVIEWER_REGISTRY.json |
| 76 | f058cef950528a1d | superagent/03_briefs/D-281_BRIEF.md (KURULUM duzeltmesi uygulanmis: birincil 100milionseek.top deepseek-v4.1-flash-free; yedek api.eu.munito.ai/inference deepseek-ai/deepseek-v4.1-flash-1214) |
| 39 | a46edc5307a4a0a8 | superagent/03_briefs/D-281_allowlist.json |
| 363 | c20f9bc2db3e6653 | superagent/00_charter/DECISION_LOG.md |

## Olcumler (Linux, sahte API/saglayici; gercek API ve Windows UNVERIFIED)
- `review_runner.py --self-test` 76/76 PASS (W1-W5 harness+rename, F1-F11 failover/kota/kapasite/akis-siniri, G1-G2 env-esleme).
- `review_provenance.py --self-test` 40/40 PASS (N25-N33 harness/rename/removed/regresyon).
- `review_closing.py --self-test` 6/6; `ci_gate.py --self-test` 113/113 PASS.
- Mutasyonlar 8/8 yakalaniyor (review_v7x_mutasyon.py: harness, failover, anahtar karistirma, validator kontrolleri, previous_filename, gunluk-limit).
- Tam dongu provasi (runner.main -> artifact -> closing -> validate) 6/6 PASS; birincil 503'te yedekten yanit, artifact reviewer_model=model-b.
- `ci_gate --base 3913d591 --head c45dd15 --branch d-281-v72`: TEK FAIL = inceleme kaydi eksik (beklenen); baska FAIL yok.
- Once-FAIL repro'lari: v7.1 iki boslugu da kabul ediyordu; v7.2 renamed-away workflow'u ve gunluk-limit metnini kaciriyordu, review.yml'de fallback env yoktu.

## TRAP / durustluk
- Bagimsiz on inceleme: bu karar FULL_SECURE kapsaminda; DeepSeek tam incelemesi teslimde BASLADI, sonucu bu rapora sonradan islenir. Kendi calismam bagimsiz inceleme sayilmaz.
- Gevsetilen test YOK; F3 gercek davranisa sikistirildi (iki ardisik cagri). Limit supersession beyani: review_runner 1520, review_provenance 480 (allowlist'te).
- commit/verify/denetim BUILDER isi degildir; merge kullanicinindir.

## Acik gap'ler
`[CAPABILITY_GAP: prompt_injection]` (yapisal; nonce ayraci guclendirir ama kanitlayamaz) · `[CAPABILITY_GAP: artifact_delete]` (artifact/run silme laundering) · `[CAPABILITY_GAP: review_provenance]` bu kararla kapaniyor, bootstrap PR claude/deepseek/human kaydiyla · test-dosyasi zayiflatma harness kurali disinda (modele kapsamli icerik gidiyor ama mekanik karsiligi yok) · write_closing atomik degil (dusuk) · api.eu.munito.ai erisilebilirlik UNVERIFIED · Windows UNVERIFIED.

## DECISION_LOG satiri (guncel metin, taslak — inceleme sonucu UYDURULMADI)
| **D-281** | 2026-12-25 · review provenance: korunan-yol review kaydi GitHub Actions `workflow_run` artifact'inden provenance zinciriyle mekanik dogrulanir; harness degisikligi (workflow/ci_verify) Actions-kokenli kaydi gecersiz kilar, regresyon salt-ekleme serbest; istege bagli saglayici yedegi (429/5xx/kopma failover, 401/402/gunluk-kota kosu-boyu kapanma, anahtar-host baglama) · LIMIT SUPERSESSION: review_runner 1520, review_provenance 480 · prompt_injection ve artifact-silme gap'leri acik · kurulum PR'i claude/deepseek/human kaydiyla kapanir (harness tasarim geregi) · bagimsiz inceleme: bekleniyor |
