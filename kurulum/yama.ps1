# Thronebreaker: The Witcher Tales - Türkçe Yama: kurulum ve kaldırma (Kur.bat / Kaldir.bat bunu çağırır)
# Pakette oyun dosyası yoktur. yama.bin yalnızca farkları içerir: oyuncunun kendi dosyası açılır,
# fark uygulanır ve sonuç SHA-256 ile doğrulanır.
param(
    [ValidateSet('Kur', 'Kaldir')][string]$Islem = 'Kur',
    [string]$Oyun,
    # Oyun büyük harfleri Windows'un bölge ayarına göre yapar. tr: Türkçe/Azerbaycanca bölge, diger: ötekiler
    [ValidateSet('', 'tr', 'diger')][string]$Harf = ''
)
$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$exe = 'Thronebreaker.exe'

$kod = @"
using System; using System.Collections.Generic; using System.IO; using System.IO.Compression; using System.Text;
public class TbDosya { public string Rel, Eski; public string[] Yeni = new string[2]; public int[] Atlas; public int[] Boy = new int[2]; public byte[][] Fark = new byte[2][]; }
public static class TbYama {
    static string Hex(byte[] b) { return BitConverter.ToString(b).Replace("-", ""); }
    public static List<TbDosya> Oku(string yol) {
        List<TbDosya> l = new List<TbDosya>();
        using (FileStream fs = File.OpenRead(yol)) {
            byte[] m = new byte[5]; fs.Read(m, 0, 5); if (Encoding.ASCII.GetString(m) != "TBTR1") throw new Exception("yama.bin bozuk. Paketi yeniden indirin.");
            using (BinaryReader r = new BinaryReader(new BufferedStream(new GZipStream(fs, CompressionMode.Decompress), 65536))) {
                for (int n = r.ReadInt32(); n > 0; n--) {
                    TbDosya d = new TbDosya(); d.Rel = Encoding.UTF8.GetString(r.ReadBytes(r.ReadUInt16())); d.Eski = Hex(r.ReadBytes(32));
                    d.Atlas = new int[r.ReadInt32()]; for (int i = 0; i < d.Atlas.Length; i++) d.Atlas[i] = r.ReadInt32();
                    for (int v = 0; v < 2; v++) {
                        d.Yeni[v] = Hex(r.ReadBytes(32)); d.Boy[v] = r.ReadInt32();
                        MemoryStream o = new MemoryStream(); BinaryWriter w = new BinaryWriter(o); int k = r.ReadInt32(); w.Write(k);
                        for (; k > 0; k--) { int e = r.ReadInt32(); w.Write(e); w.Write(r.ReadInt32()); w.Write(r.ReadInt32()); w.Write(r.ReadBytes(e)); }
                        w.Flush(); d.Fark[v] = o.ToArray();
                    }
                    l.Add(d);
                }
            }
        }
        return l;
    }
    static int B32(byte[] b, int p) { return b[p] << 24 | b[p + 1] << 16 | b[p + 2] << 8 | b[p + 3]; }
    static int Lz4(byte[] s, int i, int n, byte[] d, int o) {
        int e = i + n;
        while (i < e) {
            int t = s[i++], l = t >> 4, b;
            if (l == 15) do { b = s[i++]; l += b; } while (b == 255);
            Buffer.BlockCopy(s, i, d, o, l); i += l; o += l; if (i >= e) break;
            int off = s[i] | s[i + 1] << 8; i += 2; int m = t & 15;
            if (m == 15) do { b = s[i++]; m += b; } while (b == 255);
            for (m += 4; m > 0; m--, o++) d[o] = d[o - off];
        }
        return o;
    }
    static int Ac(byte[] s, int i, int n, byte[] d, int o, int tur) {
        if (tur == 0) { Buffer.BlockCopy(s, i, d, o, n); return o + n; }
        if (tur == 2 || tur == 3) return Lz4(s, i, n, d, o);
        throw new Exception("Bilinmeyen sıkıştırma: " + tur);
    }
    // UnityFS (Unity 2022.3) paketinin açılmış verisi
    static byte[] Paket(byte[] r) {
        int p = 12; while (r[p++] != 0) { } while (r[p++] != 0) { }
        p += 8; int ci = B32(r, p), ui = B32(r, p + 4), fl = B32(r, p + 8); p = (p + 12 + 15) & ~15;
        byte[] inf = new byte[ui];
        if ((fl & 0x80) != 0) Ac(r, r.Length - ci, ci, inf, 0, fl & 63); else { Ac(r, p, ci, inf, 0, fl & 63); p += ci; }
        if ((fl & 0x200) != 0) p = (p + 15) & ~15;
        int n = B32(inf, 16), top = 0; for (int i = 0; i < n; i++) top += B32(inf, 20 + i * 10);
        byte[] d = new byte[top]; int o = 0;
        for (int i = 0; i < n; i++) { int q = 20 + i * 10, c = B32(inf, q + 4); o = Ac(r, p, c, d, o, inf[q + 9] & 63); p += c; }
        return d;
    }
    // BC7 -> yalnızca alfa kanalı (yazı tipi atlası, 1024x1024)
    static readonly int[] P2 = { 0xCCCC,0x8888,0xEEEE,0xECC8,0xC880,0xFEEC,0xFEC8,0xEC80,0xC800,0xFFEC,0xFE80,0xE800,0xFFE8,0xFF00,0xFFF0,0xF000,
        0xF710,0x008E,0x7100,0x08CE,0x008C,0x7310,0x3100,0x8CCE,0x088C,0x3110,0x6666,0x366C,0x17E8,0x0FF0,0x718E,0x399C,
        0xAAAA,0xF0F0,0x5A5A,0x33CC,0x3C3C,0x55AA,0x9696,0xA55A,0x73CE,0x13C8,0x324C,0x3BDC,0x6996,0xC33C,0x9966,0x0660,
        0x0272,0x04E4,0x4E40,0x2720,0xC936,0x936C,0x39C6,0x639C,0x9336,0x9CC6,0x817E,0xE718,0xCCF0,0x0FCC,0x7744,0xEE22 };
    static readonly int[] A2 = { 15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,2,8,2,2,8,8,15,2,8,2,2,8,8,2,2,
        15,15,6,8,2,8,15,15,2,8,2,2,2,15,15,6,6,2,6,8,15,15,2,2,15,15,15,15,15,2,2,15 };
    static readonly int[][] W = { null, null, new int[] {0,21,43,64}, new int[] {0,9,18,27,37,46,55,64}, new int[] {0,4,9,13,17,21,26,30,34,38,43,47,51,55,60,64} };
    static readonly int[][] M = { null, new int[] {2,6,0,0,6,0,0,1,3,0}, null, new int[] {2,6,0,0,7,0,1,0,2,0},
        new int[] {1,0,2,1,5,6,0,0,2,3}, new int[] {1,0,2,0,7,8,0,0,2,2}, new int[] {1,0,0,0,7,7,1,0,4,0}, new int[] {2,6,0,0,5,5,1,0,2,0} };
    static byte[] src; static int bas, pos;
    static int Rd(int n) { int r = 0; for (int i = 0; i < n; i++, pos++) r |= (src[bas + (pos >> 3)] >> (pos & 7) & 1) << i; return r; }
    static void Blok(int at, byte[] d, int o) {
        bas = at; pos = 0; int m = 0; while (m < 8 && Rd(1) == 0) m++;
        if (m == 8) return;
        if (M[m] == null) throw new Exception("Beklenmeyen BC7 bloğu.");
        int[] q = M[m]; int ns = q[0], part = Rd(q[1]), rot = Rd(q[2]), isel = Rd(q[3]), ne = ns * 2;
        int[,] E = new int[4, 4];
        for (int c = 0; c < 4; c++) for (int i = 0; i < ne; i++) E[c, i] = c < 3 ? Rd(q[4]) : Rd(q[5]);
        int[] ps = null;
        if (q[6] == 1) { ps = new int[ne]; for (int i = 0; i < ne; i++) ps[i] = Rd(1); }
        else if (q[7] == 1) { ps = new int[ne]; for (int i = 0; i < ns; i++) ps[2 * i] = ps[2 * i + 1] = Rd(1); }
        for (int c = 0; c < 4; c++) for (int i = 0; i < ne; i++) {
            int n = c < 3 ? q[4] : q[5], x = E[c, i]; if (n == 0) { E[c, i] = 255; continue; }
            if (ps != null) { x = x << 1 | ps[i]; n++; }
            x <<= 8 - n; E[c, i] = x | x >> n;
        }
        int an = ns == 1 ? 0 : A2[part]; int[] I = new int[16], J = I;
        for (int i = 0; i < 16; i++) I[i] = Rd(q[8] - (i == 0 || i == an ? 1 : 0));
        if (q[9] > 0) { J = new int[16]; for (int i = 0; i < 16; i++) J[i] = Rd(q[9] - (i == 0 ? 1 : 0)); }
        int[] wc = W[q[8]], wa = W[q[9] > 0 ? q[9] : q[8]];
        if (isel == 1) { int[] t = I; I = J; J = t; t = wc; wc = wa; wa = t; }
        int ch = rot > 0 ? rot - 1 : 3;
        for (int i = 0; i < 16; i++) {
            int s = ns == 1 ? 0 : (P2[part] >> i & 1) * 2, w = ch == 3 ? wa[J[i]] : wc[I[i]];
            d[o + (i >> 2) * 1024 + (i & 3)] = (byte)(((64 - w) * E[ch, s] + w * E[ch, s + 1] + 32) >> 6);
        }
    }
    public static byte[] Uygula(byte[] ham, TbDosya f, int v) {
        byte[] s = ham;
        if (ham.Length > 8 && Encoding.ASCII.GetString(ham, 0, 7) == "UnityFS") s = Paket(ham);
        if (f.Atlas.Length > 0) {
            int n = s.Length; byte[] g = new byte[n + f.Atlas.Length * 1048576]; Buffer.BlockCopy(s, 0, g, 0, n); src = s;
            for (int a = 0; a < f.Atlas.Length; a++) for (int b = 0; b < 65536; b++) Blok(f.Atlas[a] + b * 16, g, n + a * 1048576 + (b >> 8) * 4096 + (b & 255) * 4);
            s = g;
        }
        byte[] k = f.Fark[v], r = new byte[f.Boy[v]]; int p = 4, o = 0;
        for (int i = BitConverter.ToInt32(k, 0); i > 0; i--) {
            int e = BitConverter.ToInt32(k, p), at = BitConverter.ToInt32(k, p + 4), l = BitConverter.ToInt32(k, p + 8); p += 12;
            Buffer.BlockCopy(k, p, r, o, e); p += e; o += e; Buffer.BlockCopy(s, at, r, o, l); o += l;
        }
        return r;
    }
}
"@

function Test-Game($d) { $d -and (Test-Path -LiteralPath (Join-Path $d $exe)) }
$sha = [Security.Cryptography.SHA256]::Create()
function Get-Sha([byte[]]$b) { [BitConverter]::ToString($sha.ComputeHash($b)) -replace '-' }
function Get-FileSha($p) { if ([IO.File]::Exists($p)) { Get-Sha ([IO.File]::ReadAllBytes($p)) } else { '' } }

function Find-Game {
    $d = $here
    while ($d) { if (Test-Game $d) { return $d }; $d = Split-Path -Parent $d }
    $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
    if ($steam) {
        $libs = @($steam)
        $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            $libs += [regex]::Matches([IO.File]::ReadAllText($vdf), '"path"\s+"([^"]+)"') | ForEach-Object { $_.Groups[1].Value -replace '\\\\', '\' }
        }
        foreach ($l in $libs) { $g = "$l\steamapps\common\Thronebreaker The Witcher Tales" -replace '/', '\'; if (Test-Game $g) { return $g } }
    }
    Write-Host 'Oyun klasörü bulunamadı.' -ForegroundColor Yellow
    return (Read-Host "$exe dosyasının bulunduğu klasörün yolunu yapıştırın").Trim('" ')
}

$dogrula = 'Steam > Thronebreaker > Özellikler > Yüklü Dosyalar > "Oyun dosyalarının bütünlüğünü doğrula"'
try {
    if (-not $Oyun) { $Oyun = Find-Game }
    if (-not (Test-Game $Oyun)) { throw "$exe bulunamadı: $Oyun" }
    Write-Host "Oyun klasörü: $Oyun"
    if (Get-Process -Name 'Thronebreaker' -ErrorAction SilentlyContinue) { throw 'Oyun çalışıyor. Önce oyunu kapatın.' }
    if (-not $Harf) { $Harf = if ([Globalization.CultureInfo]::CurrentCulture.TwoLetterISOLanguageName -in 'tr', 'az') { 'tr' } else { 'diger' } }
    $v = [int]($Harf -eq 'diger')
    $kok = Join-Path $Oyun 'Thronebreaker_Data\StreamingAssets'
    $yedek = Join-Path $Oyun '_tr_yama_yedek'
    Add-Type -TypeDefinition $kod
    Write-Host 'Dosyalar denetleniyor...'

    # Her dosyanın durumu: ozgun / yamali / farkli. Bu aşamada hiçbir dosya değişmez.
    $liste = foreach ($f in [TbYama]::Oku("$here\yama.bin")) {
        $rel = $f.Rel -replace '/', '\'; $yol = Join-Path $kok $rel; $h = Get-FileSha $yol
        $durum = if ($h -eq $f.Eski) { 'ozgun' } elseif ($h -in $f.Yeni) { 'yamali' } else { 'farkli' }
        [pscustomobject]@{ Rel = $rel; Yol = $yol; Yedek = (Join-Path $yedek $rel); F = $f; Eski = $f.Eski; Yeni = $f.Yeni[$v]; Simdi = $h; Durum = $durum; Gecici = "$yol.tr_gecici" }
    }

    if ($Islem -eq 'Kur') {
        $farkli = @($liste | Where-Object Durum -eq 'farkli')
        if ($farkli) {
            $farkli | Select-Object -First 5 | ForEach-Object { Write-Host "  farklı sürüm: $($_.Rel)" -ForegroundColor Yellow }
            throw "$($farkli.Count) oyun dosyası bu yamanın hazırlandığı sürümle aynı değil. Hiçbir dosya değiştirilmedi.`nÖnce şunu deneyin: $dogrula"
        }
        $is = @($liste | Where-Object { $_.Simdi -ne $_.Yeni })
        if (-not $is) { Write-Host "`nTürkçe yama zaten kurulu." -ForegroundColor Green; exit 0 }
        Write-Host "Hazırlanıyor: $($is.Count) dosya..."
        try {
            # Önce hepsini hazırla ve doğrula, sonra yedekle, en son yerleştir
            foreach ($d in $is) {
                $kaynak = if ($d.Durum -eq 'ozgun') { $d.Yol } else { $d.Yedek }
                if ((Get-FileSha $kaynak) -ne $d.Eski) { throw "Özgün dosya bulunamadı: $($d.Rel). Hiçbir dosya değiştirilmedi.`n$dogrula" }
                [byte[]]$b = [TbYama]::Uygula([IO.File]::ReadAllBytes($kaynak), $d.F, $v)
                if ((Get-Sha $b) -ne $d.Yeni) { throw "Sonuç doğrulanamadı: $($d.Rel). Hiçbir dosya değiştirilmedi." }
                [IO.File]::WriteAllBytes($d.Gecici, $b)
            }
            foreach ($d in $is) {
                if ($d.Durum -ne 'ozgun') { continue }
                [void][IO.Directory]::CreateDirectory((Split-Path $d.Yedek))
                [IO.File]::Copy($d.Yol, $d.Yedek, $true)
                if ((Get-FileSha $d.Yedek) -ne $d.Eski) { throw "Yedek alınamadı: $($d.Rel)" }
            }
            foreach ($d in $is) { Move-Item -LiteralPath $d.Gecici $d.Yol -Force }
        } finally {
            foreach ($d in $is) { if ([IO.File]::Exists($d.Gecici)) { [IO.File]::Delete($d.Gecici) } }
        }
        Write-Host "`nTürkçe yama kuruldu!" -ForegroundColor Green
        Write-Host 'Oyunda metin dili English olarak kalmalı; yama İngilizcenin yerine geçer.'
        Write-Host "Kaldırmak için: Kaldir.bat (yedek: $yedek)"
    } else {
        $eksik = @(); $n = 0
        foreach ($d in $liste) {
            if ($d.Durum -eq 'ozgun') { continue }
            if ($d.Durum -eq 'farkli') { Write-Host "  dokunulmadı (yamaya ait değil): $($d.Rel)" -ForegroundColor Yellow; continue }
            if ((Get-FileSha $d.Yedek) -eq $d.Eski) { [IO.File]::Copy($d.Yedek, $d.Yol, $true); $n++ } else { $eksik += $d.Rel }
        }
        if ($eksik) { throw "$($eksik.Count) dosyanın yedeği bulunamadı ($($eksik[0]) ...).`nŞunu kullanın: $dogrula" }
        foreach ($d in $liste) { if ([IO.File]::Exists($d.Yedek)) { [IO.File]::Delete($d.Yedek) } }
        if ((Test-Path -LiteralPath $yedek) -and -not (Get-ChildItem -LiteralPath $yedek -Recurse -File)) { Remove-Item -LiteralPath $yedek -Recurse -Force }
        Write-Host "Türkçe yama kaldırıldı ($n dosya), oyun özgün hâline döndü." -ForegroundColor Green
    }
} catch {
    Write-Host "`nHATA: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.GetBaseException() -is [UnauthorizedAccessException]) { Write-Host 'Dosyaya sağ tıklayıp "Yönetici olarak çalıştır" ile deneyin.' }
    exit 1
}