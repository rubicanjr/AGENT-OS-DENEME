# D-282 BRIEF — Actions provenance enforcement

Durum notu (2026-12-26): bagimsiz D-282 karari acilmadi; bu dosya tarihsel tasarim alt belgesi olarak D-281 tek-PR kapsamina katildi. Baglayici guncel brief `D-281_BRIEF.md`.

## KARAR ID
D-282 (tarihsel taslak numarasi) · D-281 ucu uzerine yigilmis ayri enforcement karari olarak tasarlanmisti; operator karariyla D-281 tek-PR kapsamina katildi. Bagimsiz inceleme kaydi bu brief'te uydurulmaz.

## ROL
ARCHITECT + BUILDER ayni ajan; VERIFIER GitHub Actions; COMMITTER operator. FULL_SECURE: korunan yol ve review mekanizmasi degisiyor.

## HEDEF
`REVIEWER_REGISTRY.json` icinde `github-actions.zorunlu=true` yapilarak korunan yola dokunan PR'lerde BUILDER'in ekledigi `claude`/`deepseek`/`human` kayitlari yetersiz birakilir. Gecerli tek mekanik yol D-281 provenance zincirinden gecen `github-actions` review kaydidir. D-281 golge modu bu kararla enforcement'a cevrilir.

## RESMI BELGE KANITLARI
- `pull_request_target` default-branch baglaminda kosar ve PR head'indeki guvensiz kodun calistirilmasini engeller; ancak head checkout/calistirma yapilirsa guvenlik yine bozulur: https://docs.github.com/en/actions/reference/events-that-trigger-workflows
- Repo branch protection zorunlu status check'lerin successful/skipped/neutral olmasini kabul eder, check ya da commit-status olabilir ve ayni job adinin birden cok workflow'da kullanilmasinin ambiguous status check sonucu verdigini soyler: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- Skipped job status'u `Success` raporlar: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/about-status-checks
- Ruleset "Require workflows to pass before merging" org/enterprise duzeyinde belirli workflow file gerektirebilir; repo rulesets sayfasinda bu secenek enterprise-cloud dokumaninda yer alir: https://docs.github.com/en/enterprise-cloud@latest/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets
- CODEOWNERS dosya sahibi review mekanizmasi: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners
- Reviews API `commit_id`, `state`, `user`, `author_association` dondurur; listeleme public kaynakta kimliksiz de okunabilir, yazma `Pull requests: write` ister: https://docs.github.com/en/rest/pulls/reviews
- PR yazari kendi PR'ini onaylayamaz; yazma/admin onaylari merge gereksinimine sayilir: https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews
- Branch protection required check `context` yaninda belirli `app_id` isteyebilir; `app_id` bos birakilirsa son saglayici/herhangi bir app secilebilir, `-1` acikca her app demektir: https://docs.github.com/en/rest/branches/branch-protection
- Check-run yazma REST izni yalniz GitHub App token'larina aciktir: https://docs.github.com/en/rest/checks/runs

## THREAT MODEL
1. T-legacy: BUILDER iyi bicimli ama kendi kontrolundeki deepseek/claude/human kaydini ekler. Kapanir: master'a gectikten sonra registry `zorunlu=true`; AP6.
2. T-registry-tamper: PR registry'de `zorunlu=false` yapar. Kapanir: kapi defteri TRUST/`origin/master`'dan okur; AP9. Ayrica `REVIEWER_REGISTRY.json` harness/yetki kapsamindadir; temiz Actions kaydi bile operator onayi olmadan bu PR'i acamaz (N118/AP13). PR icindeki degisiklik ancak merge sonrasi gelecegi etkiler.
3. T-artifact: sahte/silinmis/eski Actions artifact'i. D-281 validator run/artifact/digest/attestation/history zinciriyle daraltir; prompt injection ve run/log silme gap'leri acik kalir.
4. T-gate-spoof: master `ci_gate.py` okunsa bile mevcut `verify.yml` `pull_request` ile PR'in workflow tanimini kullanir; PR `gate` job'unu gercek olcumu yapmadan yesil uretebilir. Ayrica skipped job success sayilir. Bu D-282'de KAPATILMADI.
5. T-self-approval: review/yetki harness'ini degistiren PR kendi mekanizmasini onaylar. Ortak tanim `scripts/review_harness.py`: `.github/workflows/`, `scripts/ci_verify.*`, `scripts/ci_gate.py`, `scripts/review_*`, `scripts/ci_protected_paths.txt`, `scripts/office_verifier_d139.ps1`, `REVIEWER_REGISTRY.json`, `ROLE_SEPARATION.md`, `REVIEW.md`, `REVIEW_BRIEF_TEMPLATE.md` ve AGENTS/ajan yetki dosyalari. Gerekce: bunlar karar kapisini, test oracle'ini, korunan-yol kapsamini, reviewer zorunlulugunu ya da rol/review yetkisini belirler. `DECISION_LOG.md` bilincli olarak harness degildir: her karar PR'i ona kapanis satiri ekler; append-only ve karar-tekrari denetimi ci_gate'de ayrica vardir. Runner master workflow'undan kosar, PR kodunu checkout/calistirmaz; bu PR'lari inceler ve provenance'a `harness=true`+neden yazar. Validator diff ile isareti karsilastirir. Tek harness hatasi ise yalniz TRUST registrydeki sabit operator (`rubicanjr`) icin OWNER + APPROVED + current-head `commit_id` kosullu GitHub review bootstrap'i aranir; API hatasi, eski SHA, DISMISSED/CHANGES_REQUESTED, baska kullanici ve operatorun kendi PR yazari olmasi FAIL. Operatorun karar kayitlari `(submitted_at, id)` ile siralanir; submitted_at ISO8601/Z degilse ya da id int degilse FAIL. API listesinin donus sirasina guvenilmez. Login esitligi GitHub semantigine uygun casefold. Regresyon listesi kuculmesi ayri ci_gate regresyon denetimiyle hard-fail oldugu icin bootstrap disindadir. Bu insan onayidir, LLM review degildir.

## GATE SPOOF SECENEKLERI
- `pull_request_target`: gate tanimi default branch'ten gelir ve PR kodu calistirilmadigi surece T-gate-spoof'un workflow-tamper yuzeyini kapatir. Ama ayni adli baska PR workflow'unun uretecegi check ambiguity'sini tek basina kapatmaz; ayrica yanlis checkout kullanimi secret/write-token riski acar.
- `workflow_run`: default-branch tanimiyla kosar ama check'in PR head commit'ine nasil baglanacagi ve ayni-ad taklidi ayrica tasarim ister; bu kararda uygulanmadi.
- Org/enterprise ruleset required workflow: belirli workflow file'i zorunlu kilarak en guclu mekanik kapatmadir; repo kisisel repo oldugundan uygulanabilirligi UNVERIFIED/GAP.
- CODEOWNERS + required review: workflow degisikligini insan onayina baglar; operator ayari acik mi OLCULMEDI. Mekanik kapatma degildir, defense-in-depth'tir.
Sonuc: `[CAPABILITY_GAP: gate_job_spoof]` acik. Bu karar workflow davranisini degistirmez; secim operator karari + ayri PR ister.

## KABUL KRITERLERI
1. AP6: zorunlu fixture'inda claude/deepseek/human kaydi korunan PR'i geciremez.
2. AP7: github-actions + provenance OK fixture'i PASS.
3. AP8: production registry `github-actions.zorunlu=true` ve legacy kimlikler hala `kritik=true` ama korunan PR icin yetersiz.
4. AP9: PR icinde registry gevsetmek TRUST registry uzerindeki enforcement'i kapatamaz.
5. AP10-AP13: gercek `validate` + gercek runner `ci_verify.sh` siniflandirmasiyla yalniz `harness_diff` uretilir; operator onayi yoksa FAIL, gecerli onayla PASS; ek provenance hatasi onayla acilamaz; registry zorunlulugunu gevseten PR temiz AI kaydiyla bile onaysiz FAIL.
6. `review_bootstrap.py` B01-B21: API hatasi, 100-review scan cap, bot/baska kullanici, eski SHA, DISMISSED/CHANGES_REQUESTED, OWNER olmayan association, operatorun kendi PR'i, login harf-farki, ters/karisik review sirasi, bozuk submitted_at ve bozuk id -> FAIL; casefold esitlik ve en yeni APPROVED -> PASS.
7. Mutasyon: registry false, enforcement kosulu kapali, bootstrap state/SHA/scan-cap/siralama/submitted_at/id kontrolleri veya harness-diff sartinin gevsemesi self-testi dusurur.

## GECIS STRATEJISI VE GERIYE UYUMLULUK
- Merge oncesi kapi defteri `origin/master`'dan okur: D-282 PR'i, master hala `zorunlu=false` iken operator onayli claude/deepseek/human bootstrap review ile kapanabilir. Bu bilincli bootstrap'tir, mekanizmanin kendini onaylamasi degildir.
- Merge sonrası yeni korunan PR'lerde legacy kayit yeterli degildir. Korunmayan PR'lerde kayit yine bicimsel olculur ama zorunlu Actions sarti critical olmadigi icin uygulanmaz.
- Harness/workflow/gate/review/yetki dosyasi degistiren PR'ler artik Actions review alir; runner master'dan kostugu icin PR kodu calismaz, provenance `harness=true` tasir. Gate bu kaydi yalniz tek harness hatasiysa ve operatorun mekanik olculen current-head GitHub APPROVED onayi varsa kabul eder. Onay yoksa ya da ek provenance hatasi varsa PR fail-closed kalir. Onay `pull_request` gate'ini kendiliginden yeniden tetiklemez; bu karar otomatik tetikleyici eklemez. Operator onay sonrasi PR sayfasinda/Actions'ta ilgili `verify` run icin **Re-run failed jobs** (veya yeni bos commit push) yapar. D-282 PR'inin kendisi bu yolu kullanamaz cunku helper, registry alani ve harness=true ureten runner master'a ancak merge sonrasi girer.

## #118/#119/#120 ETKISI
Bu PR'lar acikken enforcement merge edilirse mevcut eski deepseek/claude/human kayitlari yeni korunan degisiklikler icin yeterli olmaz. Ya enforcement'tan once merge edilmeliler ya D-281 review workflow'undan gecerli artifact+attestation zinciri uretilmelidir. Harness/yetki degisikligi tasiyanlarda Actions artifact zincirina ek olarak operator bootstrap review gerekir. Etki kasitli kirilmadir; sessiz gecis yoktur.

## ROLLBACK
Normal rollback: registry `zorunlu=false` yapan revert PR'i. Actions review workflow saglamsa bu PR Actions provenance ile kapanabilir. Workflow bozuksa gate fail-closed kalir; acil durumda operator GitHub'da bilincli admin/merge karari verir, mekanik bypass yazilmaz. Rollback karari ve gerekcesi DECISION_LOG'a ayrica yazilir.

## GUVENILIR BAGIMSIZ KABUL YOLU
D-282 icin kabul yolu: master hala eski kapiyi kostugu icin ilk PR operatorun bagimsiz inceleme kararina ve gerekirse legacy bootstrap review kaydina baglidir; bu karar kendi kendini onaylayamaz. Merge sonrasi harness PR'lari icin yeni yol: gecerli Actions artifact zinciri + yalniz harness_diff + operatorun OWNER/current-head APPROVED onayi. Ilk PR bootstrap yarisi mekanik olarak master'da helper yokken acilmaz; bu sinir acik yazilir. Gercek GitHub sonucu UNVERIFIED.

## GERCEK GITHUB KABUL TEST PLANI (plandir, KOSULMAZ)
1. Enforcement sonrasi BUILDER'in ekledigi eski tip deepseek kaydi -> gate RED. Temizleme: deneme commit'i PR'dan dusurulur.
2. Guvenilir master workflow'un gecerli review artifact'i -> gate KABUL.
3. `verify.yml`'i degistirip sahte yesil `gate` ureten PR merge edilememeli; beklenen sonuc branch protection/review reddi. Bu test T-gate-spoof gap'ini olcer; kodda bypass yoksa sonuc UNVERIFIED kalir. Temizleme: sahte PR kapanir, dal silinir.
4. PR dalindaki workflow'dan review environment secret'ina erisim denemesi reddedilir; deger hic yazilmaz.

## LIMIT + HEDEF
- `scripts/ci_gate.py`: limit 1075, olculen 1071, pay 4; `review_runner.py` 1519/1520, `review_provenance.py` 849/850, `review_harness.py` 64/70, `review_provenance_testkit.py` 56/60, `review_bootstrap.py` limit 140, olculen 136, pay 4. Beyanli LIMIT SUPERSESSION `review_bootstrap` 130->140: API siralama taahhudu olmadigi icin submitted_at/id dogrulamasi ve ters/karisik sira testleri eklendi; test gevsetilmedi. Bicim-only bosluk sikistirilmasi yapildi; test gevsetilmedi.
- D-281 bagimlilik dosyalari icin D-281 allowlist limitleri aynen tasindi; bu kararda urun kodu davranisi degismez.

## SELF-TEST LISTESI
R1 `python3 scripts/ci_gate.py --self-test` exit 0, 119/119. R2 `python3 scripts/review_bootstrap.py --self-test` exit 0, 21/21. R3 mutasyon olcumleri raporda. R4 D-281 provenance 144/144, runner 83/83, harness 2/2 ve regression 34/34 yeniden olculur.

## CAPABILITY GAPS
`[CAPABILITY_GAP: gate_job_spoof]` D-283 uygulanana kadar acik. Operator approval bootstrap prompt injection'i KAPATMAZ; yalniz harness bootstrap'ta model ciktisina ek insan onayi arar. D-281'den devralinan `prompt_injection`, artifact/run silme, empty-change shopping, base-retarget, private-zero-cost ve llm_review_quality gap'leri acik. Gercek GitHub enforcement ve reviews API sonuclari UNVERIFIED. `[CAPABILITY_GAP: long_pr_review_lock]`: H-2/H-3 bedeli bilincli olarak gevsetilmez; 30 first-parent reuse ufku + ayni fingerprint tekrari ya da dalda 20 artifact-ureten run asimi meşru uzun PR'i kalici kilitleyebilir, kurtarma yeni PR acmaktir. `[CAPABILITY_GAP: review_scan_availability]`: H-6 bedeli de gevsetilmez; yazma yetkili biri 100 review kaydi doldurursa bootstrap fail-closed kalir, kurtarma yeni PR acmaktir. H-4 karari degismedi: regresyon listesi kuculmesi hard-fail kalir ve operator onayiyla acilmaz.

## REDDEDILENLER
Legacy reviewer fallback'i enforcement sonrasinda korunan PR icin yeniden acmak; bypass/env anahtari; PR kodunu calistiran review; org/enterprise ruleset gerektiren cozumu operator ayari olmadan uygulanmis saymak.

## CIKTI
Dosya satir+SHA256 raporu, mutation olcumu, ikinci full-history bundle. Merge kullanicinindir.
