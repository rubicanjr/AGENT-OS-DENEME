# D-281 OPERATOR KURULUM — review + authoritative gate

Bu belge operator icindir. Degerleri sohbete, loga, rapora ya da repoya yazma. Bu adimlar bu oturumda KOSULMADI; gercek sonuc UNVERIFIED.

## SIRA (degistirme)
1. D-281 PR'ini eski bootstrap riskini acikca kabul ederek merge et.
2. GitHub App `agentos-authoritative-gate` olustur.
   - Webhook kapali ya da dummy/gizli URL.
   - Repository permissions yalniz: `Checks: write`, `Contents: read`, `Actions: read`, `Pull requests: read`.
   - App'i yalniz `rubicanjr/AGENT-OS` deposuna install et.
   - Private key uret.
3. Settings -> Environments -> `gate` ac.
   - Once custom deployment branch policy = yalniz `master`.
   - Sonra `AGENTOS_GATE_PRIVATE_KEY` environment secret'ini ekle.
   - Repo-level secret olarak ayni anahtari ekleme.
4. Repo variable `AGENTOS_GATE_APP_ID` degerini App ID yap.
5. Settings -> Environments -> `review` icin ayni sira:
   - Once custom deployment branch policy = yalniz `master`.
   - Sonra `REVIEWER_API_KEY` ve varsa fallback secret'lari ekle.
   - Repo-level `REVIEWER_*` secret kalmasin.
6. Ilk authoritative-gate ve review kosularinin tamamlandigini Actions ekraninda kontrol et. Manuel `workflow_dispatch` yalniz `master` seciliyken yapilmali; deployment branch policy baska dali reddetmelidir.

## Negatif kabul denemeleri (merge korumasini degistirmeden once)
1. Bir test PR'inda ayni adli sahte yesil `agentos-gate` uretmeye calis: zorunlu check'i karsilamamali.
2. Eski head SHA icin success varken yeni push at: yeni head eski success ile acilmamali.
3. PR dalindaki workflow'dan `gate`/`review` environment secret'ina erismeyi dene: erisim reddedilmeli ve deger loglanmamali.
4. Onay govdesinde `RAPOR: <job summary'deki ilk16>` yoksa/yanlis ise gate RED kalmali. Dogrulanmis artifact yoksa job summary onay kodu gostermemelidir.
5. Master disi tabanli test PR icin `workflow_dispatch` success yazmamali; summary tabani master yapip yeniden dispatch soylemelidir.

## Son koruma degisikligi
1. Ancak negatif denemeler bekleneni verdiyse branch protection zorunlu check'ini `agentos-gate` + bu GitHub App ID'sine cevir.
2. `ubuntu` ve `windows` zorunlu kalmaya devam eder; eski `gate` job'u bu PR'da kaldirilmadigi icin gecis sirasinda adim adim gozlenir.
3. Su protection API ciktisini tarih + master SHA ile kaydet: branch `protected`, required checks, strict/up-to-date, enforce admins ve check `app_id` alanlari. Bu O-6 kabul kanitidir.

## Geri alma
1. Zorunlu check'i eski `gate` + `ubuntu` + `windows` duzenine cevir.
2. `AGENTOS_GATE_PRIVATE_KEY` environment secret'ini sil.
3. `agentos-authoritative-gate` App'ini uninstall et veya private key rotation yap.
4. Kod rollback'i D-281 PR'inin revert'idir; hicbir rollback bypass review/operator onayi yazmaz.

## Resmi belge baglantilari
- Environment ve private davranisi: https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments
- Check runs yalniz GitHub App: https://docs.github.com/en/rest/checks/runs
- Check suites/runs davranisi: https://docs.github.com/en/rest/guides/using-the-rest-api-to-interact-with-checks
- Required status check/App kaynak secimi: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- Branch protection API `app_id`: https://docs.github.com/en/rest/branches/branch-protection
- `workflow_run` ve `workflow_dispatch` default-branch davranisi: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
