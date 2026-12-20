# Korean for the words compiled into opencross.exe, without Python (tools\oc_exe_patch.py did the Japanese part):
# writes build\opencross\opencross_patch.json, the spec the installer (installer\installer.ps1) applies to the player's
# own opencross.exe, and build\opencross\opencross.exe, the reference original patched with it (to test).
#   text\oc_exe_strings.tsv  the Japanese UI words of the in-game menus (OpenCross shows them in the Japanese slot)
#   text\oc_ui_*.tsv         the English words of the settings window (Esc), the guide overlay and the multiplayer chat.
#                            An English text ending in "..." (U+2026) is a prefix: the one string of .rdata starting so.
#                            MSVC keeps one copy of equal literals, so a label equal to a word OpenCross also uses as a
#                            name (an opencross.ini section or key: [Game], Display=, Language=, Enabled=...) is that
#                            name too: such labels stay English (the build refuses them, see $IniNames).
#   the settings window's font: its UI font (ImGui, kUiRanges) gets the Hangul block instead of the currency and
#                            letter-like symbols, and Malgun Gothic instead of Segoe UI as its font file
#   the dialogue log's glyph atlas: 16384 rows instead of 4096, or ~100 px Hangul past ~800 kinds drew as nothing
# Every replacement is in place: the Korean UTF-8 must fit the original's bytes (the rest is NUL-padded).
#   powershell -ExecutionPolicy Bypass -File tools\oc_exe_patch.ps1 [-Original <opencross.exe>] [-GlyphsFrom <spec json>]
# -Original: an unpatched opencross.exe (default backup\opencross_0.8.3.exe). -GlyphsFrom: a spec holding the name
# entry's glyph table (default build\opencross\opencross_patch.json, which tools\oc_exe_patch.py writes the first time).
param([string]$Original = '', [string]$GlyphsFrom = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Latin = [Text.Encoding]::GetEncoding(28591)
$Utf8 = New-Object Text.UTF8Encoding($false)
$Ellipsis = [string][char]0x2026

if (-not $Original) { $Original = Join-Path $root 'backup\opencross_0.8.3.exe' }
if (-not (Test-Path -LiteralPath $Original)) { throw "no original opencross.exe: $Original" }
$outDir = Join-Path $root 'build\opencross'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$specPath = Join-Path $outDir 'opencross_patch.json'
if (-not $GlyphsFrom -and (Test-Path -LiteralPath $specPath)) { $GlyphsFrom = $specPath }
if (-not $GlyphsFrom) { throw 'no earlier spec for the name entry glyph table: run tools\oc_exe_patch.py first, or pass -GlyphsFrom' }
$prev = Get-Content -LiteralPath $GlyphsFrom -Raw -Encoding UTF8 | ConvertFrom-Json

$orig = [IO.File]::ReadAllBytes($Original)
$b = [byte[]]$orig.Clone()
$text = $Latin.GetString($b)
function Sha([byte[]]$d) { -join ([Security.Cryptography.SHA256]::Create().ComputeHash($d) | ForEach-Object { $_.ToString('X2') }) }

$pe = [BitConverter]::ToInt32($b, 0x3C)
$nsec = [BitConverter]::ToUInt16($b, $pe + 6); $opt = [BitConverter]::ToUInt16($b, $pe + 20)
$lo = 0; $hi = 0
for ($i = 0; $i -lt $nsec; $i++) {
    $s = $pe + 24 + $opt + 40 * $i
    if ([Text.Encoding]::ASCII.GetString($b, $s, 8).TrimEnd([char]0) -eq '.rdata') {
        $lo = [int][BitConverter]::ToUInt32($b, $s + 20); $hi = $lo + [int][BitConverter]::ToUInt32($b, $s + 16)
    }
}
if ($hi -le $lo) { throw '.rdata not found' }

# the offsets of a string (with its terminator) in .rdata that start right after another string's end, as the installer
# finds them: when it occurs once, a NUL byte right before is enough; else `step` NUL bytes
function Find-String([byte[]]$old, [int]$step) {
    $pat = $Latin.GetString($old)
    $loose = New-Object System.Collections.Generic.List[int]; $strict = New-Object System.Collections.Generic.List[int]
    $pos = $lo
    while ($pos -lt $hi) {
        $i = $text.IndexOf($pat, $pos, $hi - $pos, [StringComparison]::Ordinal)
        if ($i -lt 0) { break }
        # (as installer.ps1: the bytes there still hold the string, not an earlier replacement's)
        $same = $true; for ($k = 0; $k -lt $old.Length -and $same; $k++) { if ($b[$i + $k] -ne $old[$k]) { $same = $false } }
        if ($i % $step -eq 0 -and $b[$i - 1] -eq 0 -and $same) {
            $loose.Add($i)
            $zero = $true; for ($k = 1; $k -le $step; $k++) { if ($b[$i - $k] -ne 0) { $zero = $false } }
            if ($zero) { $strict.Add($i) }
        }
        $pos = $i + 1
    }
    if ($loose.Count -eq 1) { return , $loose }
    return , $strict
}

# the whole NUL-terminated strings of .rdata that start (after a NUL) with `prefix`
function Resolve-Prefix([string]$prefix) {
    $pat = $Latin.GetString($Utf8.GetBytes($prefix))
    $found = @{}
    $pos = $lo
    while ($pos -lt $hi) {
        $i = $text.IndexOf($pat, $pos, $hi - $pos, [StringComparison]::Ordinal)
        if ($i -lt 0) { break }
        if ($b[$i - 1] -eq 0) {
            $e = $text.IndexOf([char]0, $i)
            $found[$Utf8.GetString($b, $i, $e - $i)] = 1
        }
        $pos = $i + 1
    }
    return @($found.Keys)
}

function Read-Table([string]$path) {
    $rows = @()
    $n = 0
    foreach ($line in [IO.File]::ReadAllLines($path, $Utf8)) {
        $n++
        if ($n -eq 1 -or -not $line.Trim()) { continue }
        $f = $line.Split("`t")
        $rows += , @($f + @('', '', '', ''))
    }
    return $rows
}

# the placeholders of a format string, in order: printf %... and fmt {...}
# (a '%' with a blank after it is prose: "100% hit")
function Get-Holes([string]$s) { ([regex]::Matches($s, '%[-+#0]*\d*(?:\.\d+)?(?:ll|l|z|h)?[sdiuxXfcp%]|\{[^{}]*\}') | ForEach-Object { $_.Value }) -join ' ' }

$strings = New-Object System.Collections.Generic.List[object]
$problems = New-Object System.Collections.Generic.List[string]
$total = 0; $chars = @{}

function Add-Replacement([string]$enc, [string]$old, [string]$new, [string]$where) {
    if ($enc -eq 'u8') { $ob = [byte[]]($Utf8.GetBytes($old) + [byte[]](0)); $nb = $Utf8.GetBytes($new); $step = 1 }
    else { $u32 = New-Object Text.UTF32Encoding($false, $false); $ob = [byte[]]($u32.GetBytes($old) + [byte[]](0, 0, 0, 0)); $nb = $u32.GetBytes($new); $step = 4 }
    if ($nb.Length -gt $ob.Length - $step) {
        $script:problems.Add(("too long ({0} > {1} bytes): {2} -> {3}" -f $nb.Length, ($ob.Length - $step), $old, $new)); return
    }
    $hits = Find-String $ob $step
    if ($hits.Count -eq 0) { $script:problems.Add("not found: $enc $old ($where)"); return }
    foreach ($i in $hits) {
        [Array]::Copy($nb, 0, $script:b, $i, $nb.Length)
        for ($k = $nb.Length; $k -lt $ob.Length; $k++) { $script:b[$i + $k] = 0 }
    }
    $script:total += $hits.Count
    $script:strings.Add(@($enc, $old, $new))
    foreach ($ch in $new.ToCharArray()) { $script:chars[$ch] = 1 }
}

# 1) the Japanese words of the in-game menus ('\n' in the table = a line break)
foreach ($r in Read-Table (Join-Path $root 'text\oc_exe_strings.tsv')) {
    Add-Replacement $r[0] ($r[1].Replace('\n', "`n")) ($r[2].Replace('\n', "`n")) $r[3]
}
$jp = $strings.Count

# 2) the English words of the settings window
# opencross.ini's sections and keys and mod.ini's (v0.8.3: docs/formats/config.md, mods.md): never replaced
$IniNames = New-Object System.Collections.Hashtable([StringComparer]::Ordinal)
foreach ($w in ('Achievements AlwaysHit AlwaysLoot Anisotropy ArtMode Aspect Audio AutoActionTick AutoAdvance AutoAdvanceDelay ' +
        'AutoConfirm AutoHideCastHud AutoSave AutoTarget AutoTeleport AutoWalk Battle BattleAuto BgmSource CameraRelative CastGlow ' +
        'Challenges Characters Chat ChatBubbles Cheats CrtCurvature CrtGlow CrtMask DamageDealtPercent DamageTakenPercent Debug ' +
        'DepthOfField DifficultyBossesOnly Disc Disc1 Disc2 DiscDir Display DofFocusRange DofStrength Driver DumpEffects DumpModels ' +
        'DumpModelSource DumpRooms DumpStages DumpTitle DumpWeapons EdgeBlend ElementSymbols Enabled EnemyColours EnemyHpBars ' +
        'EnemyHpNumbers EnemyHpPercent EnemyHpPlace Enhancements Entrance EquipCompare ExitAfterScreenshot ExtrasUnlockAll FastRate ' +
        'Filter FilterEffects FilterRooms FovDeg FrameCap FreeElements FullPrecisionEffects Fullscreen Game GameDir GodMode ' +
        'GoldPercent Grade GridPresets Guide Height HideAchievementNotices HideFeatureIcons HideGlobalChat InstantGrowth Language ' +
        'LegacyFieldModels Lighting Log Master Matcap MaxMoney MaxParties MaxStamina Mods MoreSummons Msaa Multiplayer Music ' +
        'MusicResume Muted MuteHidesParty Name NoClip NoCraftCost OpenCrossMenu OutlineDepth Outlines OutlineWidth Panels Paths ' +
        'PlayerId Portraits Ps1Jitter Ps1ResGraphics Ps1ResUi RareLoot Record RecordsHints RecordsShowAll Region RenderScale Replay ' +
        'RetainBattleScenery RetryBattle Rim RimStrength RunSpeed SaveDir Screenshot ScreenshotTick Script ScriptMods ScriptSpeed ' +
        'Server ServerUrl SettingsH SettingsTab SettingsW SettingsX SettingsY Sfx Shaders SharedGrowth ShopAllElements ' +
        'ShopAllWeapons Showcase ShowcaseStage ShowChoice ShowChoiceFirst ShowFace ShowFlags ShowLabels ShowMessage ShowPlayers ' +
        'SlowRate Source SpellRim Ssao SsaoRange Steam StyleStrength SummonAnyTime SweepTalk SweepTicks Translucent Ui Url Video ' +
        'Voices VoiceVolume VSync WideEdgeFade WideHud Widescreen Width WindowMode Seed Spread Version Author Room ' +
        'AdminToken AutoBattle BattleBoost BattleField BattleIntroLive BattleParty Control ControlDepth DraftDir DumpTextures ' +
        'Elements Enemies FastMode FilterHD Flow ForceBranches HoldScripts Ini Key NoEncounters OptionsChange PersonaName Player ' +
        'Ps1Res ReplaceTextures SaveFile SkipBattles SkipMenus SkipMovies SlowMode SpellLights StartElements StartGear System ' +
        'Mod Rooms Items Monsters Formations ElementShops Smiths TradingPosts PartySwap KeyItems Variables Features Randomizer ' +
        'Revision Boat Backgrounds KeepLineup Reserve Requires').Split(' ')) {
    $IniNames[$w] = 1
}
$seen = New-Object System.Collections.Hashtable([StringComparer]::Ordinal)
$uiFiles = @(Get-ChildItem -LiteralPath (Join-Path $root 'text') -Filter 'oc_ui_*.tsv' | Sort-Object Name)
$uiRows = @(); foreach ($f in $uiFiles) { $uiRows += Read-Table $f.FullName }
foreach ($r in $uiRows) {
    $en = $r[0].Replace('\n', "`n"); $ko = $r[1].Replace('\n', "`n")
    if (-not $ko) { continue }
    if ($IniNames.ContainsKey($en)) { $problems.Add("an opencross.ini name, stays English: $en"); continue }
    if ($en.EndsWith($Ellipsis)) {
        $full = @(Resolve-Prefix $en.Substring(0, $en.Length - 1))
        if ($full.Count -ne 1) { $problems.Add(("prefix matches {0} strings: {1}" -f $full.Count, $en)); continue }
        $en = $full[0]
    }
    if ($seen.ContainsKey($en)) { $problems.Add("listed twice: $en"); continue }
    # a piece OpenCross joins with other text ("Version " + the version) is copied at its full length: padded with
    # blanks, not NULs, or what follows it would be cut off
    if ($en.StartsWith(' ') -or $en.EndsWith(' ')) {
        $short = $Utf8.GetByteCount($en) - $Utf8.GetByteCount($ko)
        if ($short -gt 0) { $ko += ' ' * $short }
    }
    $seen[$en] = 1
    # the Korean keeps the placeholders in order; it may drop trailing ones (an English plural 's': printf and fmt
    # ignore arguments left over)
    $he = Get-Holes $en; $hk = Get-Holes $ko
    if ($hk -ne $he -and -not ($he.StartsWith($hk + ' ') -or ($hk -eq '' -and $he -match '^\{\}$|^%s$'))) {
        $problems.Add(("placeholders differ: [{0}] vs [{1}]: {2}" -f $he, $hk, $en)); continue
    }
    Add-Replacement 'u8' $en $ko $r[2]
}
$ui = $strings.Count - $jp

# 3) the settings window's font: Malgun Gothic with the Hangul block
Add-Replacement 'u8' 'segoeui.ttf' 'malgun.ttf' 'UI font file (imgui_layer.cpp; the chat font base too)'
$bytes = @(
    , @('20004F0200206F20A020CF2000214F219021FF210000', '20004F0200206F203131633100ACA3D79021FF210000',
      'kUiRanges (imgui_layer.cpp): 20A0-20CF currency, 2100-214F letter-like -> 3131-3163 Hangul jamo, AC00-D7A3 Hangul',
      'ui-font')
)

# 4) the dialogue log's glyph atlas (render/text_batch.cpp, TextBatch::pack_glyphs): kMaxAtlasHeight 4096 -> 16384.
# The log window (ui/dialogue_log_view.cpp) puts every character of its newest 1000 entries in one atlas 2048 px wide.
# kt_70's glyphs are ~100 px square (kanji as much as our Hangul), so 4096 rows hold ~800 kinds; past that the atlas
# is packed again and what does not fit has no quad: those characters drew as nothing. 16384 rows hold all 2350
# KS X 1001 Hangul; the atlas still only grows to the rows in use (D3D12 and Vulkan allow 16384).
# v0.8.3 compiles the constant into three places of pack_glyphs:
#   drawn = {2048, 4096, 0, 0}                  mov dword [r12], 800h / mov qword [r12+4], 1000h
#   if (y + gh > 4096)                          mov [rsp+60h], eax / cmp eax, 1000h / jbe
#   tex_h = min(4096, (used_h + 95) & -32)      add edx, 5Fh / mov ecx, edx / and ecx, -20h / mov eax, 1000h /
#                                               test edx, 0FFFFF000h / cmove eax, ecx
# The check and the cap are one edit (all the bytes from the one to the other): rows past 4096 with a buffer that
# stops there would overrun it, so a build that lacks either gets neither. The first alone is harmless.
function Get-Hex([string]$h) { return [byte[]]@(for ($k = 0; $k -lt $h.Length; $k += 2) { [Convert]::ToByte($h.Substring($k, 2), 16) }) }
function To-Hex([byte[]]$d) { return -join ($d | ForEach-Object { $_.ToString('X2') }) }
function Find-Once([string]$hex) {
    $pat = $Latin.GetString((Get-Hex $hex))
    $i = $text.IndexOf($pat, [StringComparison]::Ordinal)
    if ($i -lt 0 -or $text.IndexOf($pat, $i + 1, [StringComparison]::Ordinal) -ge 0) { return -1 }
    return $i
}
$drawn = '41C704240008000049C744240400100000'
$check = '894424603D00100000762D'
$cap = '83C25F8BCA83E1E0B800100000F7C200F0FFFF0F44C1'
$at = Find-Once $drawn
if ($at -lt 0) { $problems.Add('dialogue log atlas: the drawn rect init not found once') }
else {
    $new = Get-Hex $drawn; $new[14] = 0x40
    $bytes += , @($drawn, (To-Hex $new), 'pack_glyphs drawn = {2048, 16384, 0, 0} (was 4096)', 'log-atlas')
}
$i = Find-Once $check; $j = Find-Once $cap
if ($i -lt 0 -or $j -lt $i -or $j - $i -gt 1024) { $problems.Add('dialogue log atlas: the overflow check and the height cap not found once') }
else {
    $n = $j - $i + $cap.Length / 2
    $old = [byte[]]$orig[$i..($i + $n - 1)]; $new = [byte[]]$old.Clone()
    $d = $j - $i
    if ($new[6] -ne 0x10 -or $new[$d + 10] -ne 0x10 -or $new[$d + 16] -ne 0xF0) { $problems.Add('dialogue log atlas: unexpected bytes') }
    else {
        $new[6] = 0x40; $new[$d + 10] = 0x40; $new[$d + 16] = 0xC0
        $bytes += , @((To-Hex $old), (To-Hex $new),
            'pack_glyphs: if (y + gh > 16384) ... tex_h = min(16384, (used_h + 95) & -32) (was 4096: cmp eax, mov eax and test edx 0FFFFC000h)',
            'log-atlas')
    }
}
foreach ($p in $bytes) {
    $old = [byte[]]@(for ($k = 0; $k -lt $p[0].Length; $k += 2) { [Convert]::ToByte($p[0].Substring($k, 2), 16) })
    $new = [byte[]]@(for ($k = 0; $k -lt $p[1].Length; $k += 2) { [Convert]::ToByte($p[1].Substring($k, 2), 16) })
    $i = $text.IndexOf($Latin.GetString($old), [StringComparison]::Ordinal)
    if ($i -lt 0) { $problems.Add("bytes not found: $($p[2])"); continue }
    if ($text.IndexOf($Latin.GetString($old), $i + 1, [StringComparison]::Ordinal) -ge 0) { $problems.Add("bytes found twice: $($p[2])"); continue }
    [Array]::Copy($new, 0, $b, $i, $new.Length)
}

# 5) the name entry's Hangul pages (kJpGlyphChars codes -> syllables), as tools\oc_exe_patch.py made them
$head = [byte[]]@(for ($k = 0; $k -lt $prev.glyph_table_head.Length; $k += 2) { [Convert]::ToByte($prev.glyph_table_head.Substring($k, 2), 16) })
$t = $text.IndexOf($Latin.GetString($head), $lo, $hi - $lo, [StringComparison]::Ordinal)
$glyphs = 0
if ($t -ge 0) {
    $entries = @{}; $last = -1; $i = $t
    while ($i + 8 -le $hi) {
        $key = [BitConverter]::ToUInt16($b, $i); $pad = [BitConverter]::ToUInt16($b, $i + 2); $cp = [BitConverter]::ToUInt32($b, $i + 4)
        if ($pad -ne 0 -or $cp -gt 0x10FFFF -or $key -le $last) { break }
        $entries[[int]$key] = $i; $last = $key; $i += 8
    }
    foreach ($gl in $prev.glyphs) {
        if ($entries.ContainsKey([int]$gl[0])) { [Array]::Copy([BitConverter]::GetBytes([uint32]$gl[1]), 0, $b, $entries[[int]$gl[0]] + 4, 4); $glyphs++ }
        else { $problems.Add("name entry code not in kJpGlyphChars: $($gl[0])") }
    }
} else { $problems.Add('kJpGlyphChars not found') }

[IO.File]::WriteAllBytes((Join-Path $outDir 'opencross.exe'), $b)
$spec = [ordered]@{
    version = 2
    opencross_original_sha256 = Sha $orig
    opencross_patched_sha256 = Sha $b
    strings = $strings
    bytes = @($bytes | ForEach-Object { , @($_[0], $_[1], $_[2], $_[3]) })
    glyph_table_head = $prev.glyph_table_head
    glyphs = $prev.glyphs
}
[IO.File]::WriteAllText($specPath, ($spec | ConvertTo-Json -Depth 5 -Compress), $Utf8)
"{0} strings ({1} Japanese menu words, {2} settings window words, the font file), {3} occurrences, {4} byte edits, {5} name entry cells" -f $strings.Count, $jp, $ui, $total, $bytes.Count, $glyphs
"original {0}  -> build\opencross\opencross.exe {1}" -f (Sha $orig).Substring(0, 16), (Sha $b).Substring(0, 16)
"spec -> $specPath"
foreach ($p in $problems) { "!! $p" }
if ($problems.Count) { exit 1 }
