# SABAH_KABUL - Windows ve Ofis kabul olcumu. Depoyu, ayarlari ve gorevleri DEGISTIRMEZ; gorev gondermez, 0 ACU.
# Calistirma: dosyaya sag tik > "PowerShell ile calistir". Sonuc: %LOCALAPPDATA%\agent_os\kabul\
param([string]$Repo = '')
$ErrorActionPreference = 'Continue'
$out = Join-Path $env:LOCALAPPDATA 'agent_os\kabul'
[void](New-Item -ItemType Directory -Force -Path $out)
$dosya = Join-Path $out ('kabul_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.txt')
$script:satirlar = @()
function Yaz([string]$durum, [string]$ad, [string]$not) {
  $s = '[' + $durum + '] ' + $ad + '  ' + $not
  $script:satirlar += $s
  Write-Host $s
}
& {
  if (-not $Repo) {
    # Depo yolu tahmin edilmez: ofisi acan masaustu kisayolundan yalniz okunur.
    $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'OFIS_AC.lnk'
    if (Test-Path -LiteralPath $lnk) { $Repo = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).WorkingDirectory }
  }
  if (-not $Repo) { Yaz 'FAIL' 'K0 depo' 'OFIS_AC kisayolu bulunamadi; -Repo ile yolu verin'; return }
  Yaz 'BILGI' 'Depo' $Repo
  if (-not (Test-Path -LiteralPath (Join-Path $Repo '.git'))) { Yaz 'FAIL' 'K0 depo' 'bulunamadi; -Repo ile yolu verin'; return }
  Set-Location -LiteralPath $Repo
  Yaz 'BILGI' 'PowerShell' $PSVersionTable.PSVersion.ToString()
  $head = (& git rev-parse HEAD); $dal = (& git rev-parse --abbrev-ref HEAD)
  if ($LASTEXITCODE -ne 0) { Yaz 'FAIL' 'K1 git' ('exit=' + $LASTEXITCODE); return }
  Yaz 'BILGI' 'Surum' ($dal + ' ' + $head)
  $kirli = @(& git --no-optional-locks status --porcelain --untracked-files=no)
  Yaz 'BILGI' 'Izlenen degisiklik' ([string]$kirli.Count)

  foreach ($t in @('scripts\ofis_guncelle.py', 'tools\test_office_pilot.py', 'tools\test_pilot_kanit.py')) {
    if (-not (Test-Path -LiteralPath $t)) { Yaz 'NOT VERIFIED' ('K2 ' + $t) 'bu surumde yok'; continue }
    $c = @(& python -B $t --self-test 2>&1 | ForEach-Object { [string]$_ })
    $kod = $LASTEXITCODE
    $ok = @($c | Where-Object { $_ -like '`[OK`]*' }).Count
    if ($kod -eq 0 -and $ok -gt 0) { Yaz 'PASS' ('K2 ' + $t) ('OK=' + $ok) } else { Yaz 'FAIL' ('K2 ' + $t) ('exit=' + $kod + ' OK=' + $ok)
      $c | Where-Object { $_ -like '`[FAIL`]*' -or $_ -like '*Error*' } | Select-Object -First 8 | ForEach-Object { Yaz 'BILGI' '  neden' $_ } }
  }

  if (Select-String -LiteralPath 'scripts\ofis_guncelle.py' -Pattern 'def konsol_onay' -Quiet) {
    $py = "import sys; sys.path.insert(0,'scripts'); import ofis_guncelle as o; sys.exit(9 if not (sys.stdin.isatty() and sys.stdout.isatty()) else 7 if o.konsol_onay(float(sys.argv[1])) else 3)"
    Write-Host ''
    Write-Host 'GUNCELLEME SORUSU DENEMESI: hicbir sey kurulmaz. Uc kez sorulacak.'
    foreach ($d in @(@('E yazip Enter', 60, 7), @('yalniz Enter', 60, 3), @('HICBIR TUSA BASMAYIN (10 sn)', 10, 3))) {
      Write-Host ''; Write-Host ('>>> ' + $d[0])
      $bas = Get-Date
      & python -B -c $py $d[1]
      $kod = $LASTEXITCODE; $sn = [int]((Get-Date) - $bas).TotalSeconds
      if ($kod -eq 9) { Yaz 'NOT VERIFIED' ('K3 ' + $d[0]) 'gercek konsol yok'; continue }
      if ($d[1] -eq 10 -and $sn -lt 9) { Yaz 'FAIL' ('K3 ' + $d[0]) ('sure dolmadan dondu: ' + $sn + ' sn'); continue }
      if ($kod -eq $d[2]) { Yaz 'PASS' ('K3 ' + $d[0]) ($sn.ToString() + ' sn') } else { Yaz 'FAIL' ('K3 ' + $d[0]) ('exit=' + $kod + ' beklenen=' + $d[2]) }
    }
  } else { Yaz 'NOT VERIFIED' 'K3 guncelleme sorusu' 'D-284 bu surumde yok' }

  $dok = Join-Path $Repo 'scripts\ofis_doktor.ps1'
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $dok 2>&1 | ForEach-Object { $script:satirlar += ('  ' + [string]$_); Write-Host $_ }
  Yaz 'BILGI' 'K4 ofis_doktor' ('exit=' + $LASTEXITCODE + '; ciktiyi yukarida okuyun')
  Yaz 'NOT VERIFIED' 'K5 gercek gorev' 'bu betik gorev gondermez; ayri onay ve kota ister'
}
[System.IO.File]::WriteAllText($dosya, ($script:satirlar -join "`r`n") + "`r`n", [System.Text.UTF8Encoding]::new($false))
Write-Host ''; Write-Host ('Sonuc dosyasi: ' + $dosya)
[void](Read-Host 'Kapatmak icin Enter')
