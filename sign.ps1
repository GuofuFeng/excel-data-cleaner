# ============================================
# Excel 清理工具 - 代码签名脚本
# ============================================

param(
    [string]$CertPassword = "Excel2026Secure!"
)

$ErrorActionPreference = "Stop"

# 配置
$ProjectRoot = $PSScriptRoot
$ExePath = Join-Path $ProjectRoot "dist\Excel清理工具.exe"
$PfxPath = Join-Path $ProjectRoot "code-signing-cert.pfx"
$CerPath = Join-Path $ProjectRoot "公钥证书.cer"
$CertSubject = "CN=Excel清理工具开发者"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "Excel 清理工具 - 代码签名" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# 检查 exe 是否存在
if (-not (Test-Path $ExePath)) {
    Write-Host "错误: 找不到 exe 文件" -ForegroundColor Red
    Write-Host "请先运行 PyInstaller 编译程序" -ForegroundColor Yellow
    exit 1
}

# 步骤 1: 创建自签名证书
Write-Host "[1/5] 创建自签名证书..." -ForegroundColor Green

$existingCert = Get-ChildItem Cert:\CurrentUser\My | Where-Object { $_.Subject -eq $CertSubject -and $_.HasPrivateKey }

if ($existingCert) {
    Write-Host "  找到已存在的证书" -ForegroundColor Yellow
    $cert = $existingCert
} else {
    $cert = New-SelfSignedCertificate `
        -Type CodeSigningCert `
        -Subject $CertSubject `
        -CertStoreLocation "Cert:\CurrentUser\My" `
        -NotAfter (Get-Date).AddYears(5) `
        -KeyUsage DigitalSignature `
        -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3")

    Write-Host "  证书创建成功" -ForegroundColor Green
}

# 步骤 2: 导出 PFX 证书
Write-Host ""
Write-Host "[2/5] 导出 PFX 证书..." -ForegroundColor Green

$securePassword = ConvertTo-SecureString -String $CertPassword -Force -AsPlainText
Export-PfxCertificate -Cert $cert -FilePath $PfxPath -Password $securePassword -Force | Out-Null

Write-Host "  PFX 证书已导出" -ForegroundColor Green

# 步骤 3: 导出公钥证书
Write-Host ""
Write-Host "[3/5] 导出公钥证书..." -ForegroundColor Green

Export-Certificate -Cert $cert -FilePath $CerPath -Force | Out-Null

Write-Host "  公钥证书已导出" -ForegroundColor Green

# 步骤 4: 检查 signtool
Write-Host ""
Write-Host "[4/5] 检查签名工具..." -ForegroundColor Green

$signtoolPaths = @(
    "D:\Windows Kits\bin\10.0.17763.0\x64\signtool.exe",
    "D:\Windows Kits\10\bin\10.0.17763.0\x64\signtool.exe",
    "D:\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe",
    "D:\Windows Kits\10\bin\10.0.22000.0\x64\signtool.exe",
    "D:\Windows Kits\10\bin\10.0.19041.0\x64\signtool.exe",
    "D:\Windows Kits\10\bin\10.0.18362.0\x64\signtool.exe",
    "C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe",
    "C:\Program Files (x86)\Windows Kits\10\bin\10.0.22000.0\x64\signtool.exe",
    "C:\Program Files (x86)\Windows Kits\10\bin\10.0.19041.0\x64\signtool.exe"
)

$signtool = $null
foreach ($path in $signtoolPaths) {
    if (Test-Path $path) {
        $signtool = $path
        break
    }
}

if (-not $signtool) {
    $signtool = (Get-Command signtool.exe -ErrorAction SilentlyContinue).Source
}

if (-not $signtool) {
    Write-Host "  警告: 未找到 signtool.exe" -ForegroundColor Yellow
    Write-Host "  证书已创建，但无法对 exe 签名" -ForegroundColor Yellow
    Write-Host "  PFX: $PfxPath" -ForegroundColor Cyan
    Write-Host "  CER: $CerPath" -ForegroundColor Cyan
    exit 1
}

Write-Host "  找到 signtool" -ForegroundColor Green

# 步骤 5: 对 exe 进行签名
Write-Host ""
Write-Host "[5/5] 对 exe 进行数字签名..." -ForegroundColor Green

$signArgs = @(
    "sign",
    "/f", $PfxPath,
    "/p", $CertPassword,
    "/fd", "SHA256",
    "/t", "http://timestamp.digicert.com",
    "/v",
    $ExePath
)

try {
    & $signtool $signArgs 2>&1 | Out-String | Write-Host

    if ($LASTEXITCODE -eq 0) {
        Write-Host ""
        Write-Host "===签名成功===" -ForegroundColor Green
        Write-Host ""
        Write-Host "文件位置:" -ForegroundColor Cyan
        Write-Host "  exe: $ExePath" -ForegroundColor White
        Write-Host "  证书: $CerPath" -ForegroundColor White
    } else {
        throw "签名失败"
    }
} catch {
    Write-Host ""
    Write-Host "错误: 签名失败" -ForegroundColor Red
    exit 1
}
