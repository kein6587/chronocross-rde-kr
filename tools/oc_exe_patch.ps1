# Korean for the words compiled into opencross.exe, without Python (tools\oc_exe_patch.py did the Japanese part):
# writes build\opencross\opencross_patch.json, the spec the installer (installer\installer.ps1) applies to the player's
# own opencross.exe, and build\opencross\opencross.exe, the newest original patched with it (to test).
#   text\oc_exe_strings.tsv  the Japanese UI words of the in-game menus (OpenCross shows them in the Japanese slot)
#   text\oc_ui_*.tsv         the English words of the settings window (Esc), the guide overlay and the multiplayer chat.
#                            An English text ending in "..." (U+2026) is a prefix: the one string of .rdata starting so
#                            (in each original; a prefix that gives another string in another original is refused:
#                            OpenCross reworded it, so give each wording a longer prefix and its own Korean).
#                            MSVC keeps one copy of equal literals, so a label equal to a word OpenCross also uses as a
#                            name (an opencross.ini section or key: [Game], Display=, Language=, Enabled=...) is that
#                            name too: such labels stay English (the build refuses them, see $IniNames).
#   the settings window's font: its UI font (ImGui, kUiRanges) gets the Hangul block instead of the currency and
#                            letter-like symbols, and Malgun Gothic instead of Segoe UI as its font file
#   the dialogue log's glyph atlas: 16384 rows instead of 4096, or ~100 px Hangul past ~800 kinds drew as nothing
# Every replacement is in place: the Korean UTF-8 must fit the original's bytes (the rest is NUL-padded).
# One spec for every OpenCross release it was made against (-Original, oldest first; default every
# backup\opencross_<version>.exe by its file version): every row is looked for in each of them, and the spec holds
#   strings        what the newest has (the installer counts those it does not find)
#   strings_older  what only older ones have (texts a newer OpenCross reworded or dropped)
#   known          each original's SHA-256 and that of what the installer makes of it (it refuses another result)
# The finding and the patching are the installer's own functions (Find-OcString, Patch-OpenCross, taken from
# installer\installer.ps1), so the hashes here are what it makes.
#   powershell -ExecutionPolicy Bypass -File tools\oc_exe_patch.ps1 [-Original "<exe>|<exe>..."] [-GlyphsFrom <spec json>]
# -GlyphsFrom: a spec holding the name entry's glyph table (default build\opencross\opencross_patch.json, which
# tools\oc_exe_patch.py writes the first time).
param([string[]]$Original = @(), [string]$GlyphsFrom = '')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Latin = [Text.Encoding]::GetEncoding(28591)
$Utf8 = New-Object Text.UTF8Encoding($false)
$U32 = New-Object Text.UTF32Encoding($false, $false)
$Ellipsis = [string][char]0x2026

# the installer's functions
$ast = [Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'installer\installer.ps1'), [ref]$null, [ref]$null)
foreach ($fn in 'Get-HexBytes', 'Get-Rdata', 'Test-At', 'Test-NotText', 'Find-OcString', 'Patch-OpenCross') {
    $f = $ast.Find({ param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $fn }, $true)
    if (-not $f) { throw "installer\installer.ps1 has no function $fn" }
    . ([scriptblock]::Create($f.Extent.Text))
}

# -File hands "a,b" over as one string: several originals are given as "a|b"
$Original = @($Original | ForEach-Object { $_ -split '\|' } | Where-Object { $_ })
if (-not $Original) {
    $Original = @(Get-ChildItem -LiteralPath (Join-Path $root 'backup') -Filter 'opencross_*.exe' |
        Sort-Object { [version]$_.VersionInfo.FileVersion } | ForEach-Object { $_.FullName })
}
if (-not $Original) { throw 'no original opencross.exe: keep them as backup\opencross_<version>.exe (or pass -Original)' }
$outDir = Join-Path $root 'build\opencross'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$specPath = Join-Path $outDir 'opencross_patch.json'
if (-not $GlyphsFrom -and (Test-Path -LiteralPath $specPath)) { $GlyphsFrom = $specPath }
if (-not $GlyphsFrom) { throw 'no earlier spec for the name entry glyph table: run tools\oc_exe_patch.py first, or pass -GlyphsFrom' }
$prev = Get-Content -LiteralPath $GlyphsFrom -Raw -Encoding UTF8 | ConvertFrom-Json

function Sha([byte[]]$d) { -join ([Security.Cryptography.SHA256]::Create().ComputeHash($d) | ForEach-Object { $_.ToString('X2') }) }

$vers = New-Object System.Collections.Generic.List[object]
foreach ($p in $Original) {
    if (-not (Test-Path -LiteralPath $p)) { throw "no such file: $p" }
    $bytes = [IO.File]::ReadAllBytes($p)
    $r = Get-Rdata $bytes
    $vers.Add([pscustomobject]@{ path = $p; version = [string](Get-Item -LiteralPath $p).VersionInfo.FileVersion; bytes = $bytes
        text = $Latin.GetString($bytes); lo = $r[0]; hi = $r[1] })
}
$newest = $vers[$vers.Count - 1]

# the whole NUL-terminated strings of an original's .rdata that start with `prefix` where a string starts (as Find-OcString
# takes them: right after a NUL, or on a 16-byte boundary after bytes that are no text)
function Resolve-Prefix($v, [string]$prefix) {
    $pat = $Latin.GetString($Utf8.GetBytes($prefix))
    $found = New-Object System.Collections.Generic.List[string]
    $pos = $v.lo
    while ($pos -lt $v.hi) {
        $i = $v.text.IndexOf($pat, $pos, $v.hi - $pos, [StringComparison]::Ordinal)
        if ($i -lt 0) { break }
        if ($v.bytes[$i - 1] -eq 0 -or ($i % 16 -eq 0 -and (Test-NotText $v.bytes $i))) {
            $e = $v.text.IndexOf([char]0, $i)
            $s = $Utf8.GetString($v.bytes, $i, $e - $i)
            if (-not $found.Contains($s)) { $found.Add($s) }
        }
        $pos = $i + 1
    }
    return , $found
}

function Get-Old([string]$enc, [string]$s) {
    if ($enc -eq 'u8') { return , [byte[]]($Utf8.GetBytes($s) + [byte[]](0)) }
    return , [byte[]]($U32.GetBytes($s) + [byte[]](0, 0, 0, 0))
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

$entries = New-Object System.Collections.Generic.List[object]
$index = New-Object System.Collections.Hashtable([StringComparer]::Ordinal)
$problems = New-Object System.Collections.Generic.List[string]

# one replacement, with the originals it is found in
function Add-Entry([string]$enc, [string]$old, [string]$new, [string]$where, [string]$kind) {
    $ob = Get-Old $enc $old
    if ($enc -eq 'u8') { $nb = $Utf8.GetBytes($new); $step = 1 } else { $nb = $U32.GetBytes($new); $step = 4 }
    if ($nb.Length -gt $ob.Length - $step) {
        $script:problems.Add(("too long ({0} > {1} bytes): {2} -> {3}" -f $nb.Length, ($ob.Length - $step), $old, $new)); return
    }
    $key = "$enc`t$old"
    if ($script:index.ContainsKey($key)) {
        if ($script:index[$key].new -cne $new) { $script:problems.Add("listed twice, with another Korean: $enc $old") }
        return
    }
    $in = @(foreach ($v in $script:vers) { (Find-OcString $v.bytes $v.text $v.lo $v.hi $ob $step).Count -gt 0 })
    if (-not ($in -contains $true)) { $script:problems.Add("not found in any original: $enc $old ($where)"); return }
    $e = [pscustomobject]@{ enc = $enc; old = $old; new = $new; where = $where; kind = $kind; in = $in }
    $script:index[$key] = $e
    $script:entries.Add($e)
}

# 1) the Japanese words of the in-game menus ('\n' in the table = a line break)
foreach ($r in Read-Table (Join-Path $root 'text\oc_exe_strings.tsv')) {
    Add-Entry $r[0] ($r[1].Replace('\n', "`n")) ($r[2].Replace('\n', "`n")) $r[3] 'jp'
}

# 2) the English words of the settings window
# opencross.ini's sections and keys and mod.ini's (v0.8.3: docs/formats/config.md, mods.md; v0.8.4: the floating text
# and detail panel addons, the pad shortcuts, [Jukebox]) and the switch names the Mods tab draws its icons by: never replaced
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
        'Revision Boat Backgrounds KeepLineup Reserve Requires ' +
        'FloatingText StatusApplied StatusResisted StatusCured StatusEnded StatChanges Seals GuardEffects Steals Traps WeakResist ' +
        'Counters Critical StatusTicks Stamina Gauge HideStatusMessages HideStealMessages HideSealMessages HideGuardMessages ' +
        'ColourGain ColourHarm ColourFaded ColourPlain ColourHighlight ColourLoot ColourWeak DetailedDescriptions StatusChance ' +
        'ConsumIcon SmallText NeedsTelePorter TelePorterAnywhere PadShortcuts Jukebox Party Panel').Split(' ')) {
    $IniNames[$w] = 1
}
$seen = New-Object System.Collections.Hashtable([StringComparer]::Ordinal)
$uiFiles = @(Get-ChildItem -LiteralPath (Join-Path $root 'text') -Filter 'oc_ui_*.tsv' | Sort-Object Name)
$uiRows = @(); foreach ($f in $uiFiles) { $uiRows += Read-Table $f.FullName }
foreach ($r in $uiRows) {
    $en = $r[0].Replace('\n', "`n"); $ko = $r[1].Replace('\n', "`n")
    if (-not $ko) { continue }
    if ($IniNames.ContainsKey($en)) { $problems.Add("an opencross.ini name, stays English: $en"); continue }
    $fulls = New-Object System.Collections.Generic.List[string]
    if ($en.EndsWith($Ellipsis)) {
        $prefix = $en.Substring(0, $en.Length - 1)
        foreach ($v in $vers) {
            $m = Resolve-Prefix $v $prefix
            if ($m.Count -gt 1) { $problems.Add(("prefix matches {0} strings in v{1}: {2}" -f $m.Count, $v.version, $en)) }
            elseif ($m.Count -eq 1 -and -not $fulls.Contains($m[0])) { $fulls.Add($m[0]) }
        }
        if ($fulls.Count -eq 0) { $problems.Add("prefix matches no string: $en"); continue }
        if ($fulls.Count -gt 1) { $problems.Add("prefix gives another string in another original (reworded: one row per wording): $en"); continue }
    } else { $fulls.Add($en) }
    $full = $fulls[0]
    if ($seen.ContainsKey($full)) { $problems.Add("listed twice: $full"); continue }
    $seen[$full] = 1
    # a piece OpenCross joins with other text ("Version " + the version) is copied at its full length: padded with
    # blanks, not NULs, or what follows it would be cut off
    if ($full.StartsWith(' ') -or $full.EndsWith(' ')) {
        $short = $Utf8.GetByteCount($full) - $Utf8.GetByteCount($ko)
        if ($short -gt 0) { $ko += ' ' * $short }
    }
    # the Korean keeps the placeholders in order; it may drop trailing ones (an English plural 's': printf and fmt
    # ignore arguments left over)
    $he = Get-Holes $full; $hk = Get-Holes $ko
    if ($hk -ne $he -and -not ($he.StartsWith($hk + ' ') -or ($hk -eq '' -and $he -match '^\{\}$|^%s$'))) {
        $problems.Add(("placeholders differ: [{0}] vs [{1}]: {2}" -f $he, $hk, $full)); continue
    }
    Add-Entry 'u8' $full $ko $r[2] 'ui'
}

# 3) the settings window's font: Malgun Gothic with the Hangul block
Add-Entry 'u8' 'segoeui.ttf' 'malgun.ttf' 'UI font file (imgui_layer.cpp; the chat font base too)' 'font'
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
# v0.8.3 and v0.8.4 compile the constant into three places of pack_glyphs (the same bytes in both):
#   drawn = {2048, 4096, 0, 0}                  mov dword [r12], 800h / mov qword [r12+4], 1000h
#   if (y + gh > 4096)                          mov [rsp+60h], eax / cmp eax, 1000h / jbe
#   tex_h = min(4096, (used_h + 95) & -32)      add edx, 5Fh / mov ecx, edx / and ecx, -20h / mov eax, 1000h /
#                                               test edx, 0FFFFF000h / cmove eax, ecx
# The check and the cap are one edit (all the bytes from the one to the other): rows past 4096 with a buffer that
# stops there would overrun it, so a build that lacks either gets neither. The first alone is harmless.
# The bytes are taken from the newest original.
function Get-Hex([string]$h) { return [byte[]]@(for ($k = 0; $k -lt $h.Length; $k += 2) { [Convert]::ToByte($h.Substring($k, 2), 16) }) }
function To-Hex([byte[]]$d) { return -join ($d | ForEach-Object { $_.ToString('X2') }) }
function Find-Once($v, [string]$hex) {
    $pat = $Latin.GetString((Get-Hex $hex))
    $i = $v.text.IndexOf($pat, [StringComparison]::Ordinal)
    if ($i -lt 0 -or $v.text.IndexOf($pat, $i + 1, [StringComparison]::Ordinal) -ge 0) { return -1 }
    return $i
}
$drawn = '41C704240008000049C744240400100000'
$check = '894424603D00100000762D'
$cap = '83C25F8BCA83E1E0B800100000F7C200F0FFFF0F44C1'
$at = Find-Once $newest $drawn
if ($at -lt 0) { $problems.Add('dialogue log atlas: the drawn rect init not found once') }
else {
    $new = Get-Hex $drawn; $new[14] = 0x40
    $bytes += , @($drawn, (To-Hex $new), 'pack_glyphs drawn = {2048, 16384, 0, 0} (was 4096)', 'log-atlas')
}
$i = Find-Once $newest $check; $j = Find-Once $newest $cap
if ($i -lt 0 -or $j -lt $i -or $j - $i -gt 1024) { $problems.Add('dialogue log atlas: the overflow check and the height cap not found once') }
else {
    $n = $j - $i + $cap.Length / 2
    $old = [byte[]]$newest.bytes[$i..($i + $n - 1)]; $new = [byte[]]$old.Clone()
    $d = $j - $i
    if ($new[6] -ne 0x10 -or $new[$d + 10] -ne 0x10 -or $new[$d + 16] -ne 0xF0) { $problems.Add('dialogue log atlas: unexpected bytes') }
    else {
        $new[6] = 0x40; $new[$d + 10] = 0x40; $new[$d + 16] = 0xC0
        $bytes += , @((To-Hex $old), (To-Hex $new),
            'pack_glyphs: if (y + gh > 16384) ... tex_h = min(16384, (used_h + 95) & -32) (was 4096: cmp eax, mov eax and test edx 0FFFFC000h)',
            'log-atlas')
    }
}

# 5) the jamo name entry (tools\oc_name_kr.py: a consonant, a vowel and a final join into a syllable; special characters):
# its edits for each original and its two tabs' labels. An original it has no edits for keeps the syllable pages of `glyphs`.
$jamoPath = Join-Path $outDir 'oc_name_kr.json'
if (-not (Test-Path -LiteralPath $jamoPath)) { throw 'build\opencross\oc_name_kr.json is missing: run python -I tools\oc_name_kr.py first' }
$jamoText = [IO.File]::ReadAllText($jamoPath, $Utf8).Trim()
$jamo = $jamoText | ConvertFrom-Json
foreach ($v in $vers) { if (-not $jamo.versions.PSObject.Properties[(Sha $v.bytes)]) { $problems.Add("v$($v.version): no jamo name entry (run python -I tools\oc_name_kr.py again)") } }

# 6) the spec: strings the newest original has, then those only older ones have; the name entry's Hangul pages
# (kJpGlyphChars codes -> syllables) as tools\oc_exe_patch.py made them
$now = New-Object System.Collections.Generic.List[object]; $older = New-Object System.Collections.Generic.List[object]
foreach ($e in $entries) {
    if ($e.in[$vers.Count - 1]) { $now.Add(@($e.enc, $e.old, $e.new)) } else { $older.Add(@($e.enc, $e.old, $e.new)) }
}
$spec = [ordered]@{
    version = 3
    opencross_original_sha256 = ''
    opencross_patched_sha256 = ''
    known = @()
    strings = $now
    strings_older = $older
    bytes = @($bytes | ForEach-Object { , @($_[0], $_[1], $_[2], $_[3]) })
    glyph_table_head = $prev.glyph_table_head
    glyphs = $prev.glyphs
}
# the spec's text: the jamo part as oc_name_kr.py wrote it (ConvertTo-Json would wrap its nested arrays)
function Get-SpecText { $t = $spec | ConvertTo-Json -Depth 5 -Compress; return $t.Substring(0, $t.Length - 1) + ',"name_jamo":' + $jamoText + '}' }
# what the installer makes of each original, from the spec as it reads it
$parsed = (Get-SpecText) | ConvertFrom-Json
$known = New-Object System.Collections.Generic.List[object]
$report = New-Object System.Collections.Generic.List[string]
foreach ($v in $vers) {
    $b = [byte[]]$v.bytes.Clone()
    $res = Patch-OpenCross $b $parsed
    $sha = Sha $b
    $known.Add([ordered]@{ version = $v.version; original = (Sha $v.bytes); patched = $sha })
    $report.Add(("v{0} {1}: {2} string places, {3} strings of the newest not in it, {4} name record codes, jamo name entry {5}, {6} byte edits ({7}) -> {8}" -f
        $v.version, (Sha $v.bytes).Substring(0, 8), $res.hits, $res.missing, $res.glyphs, $res.jamo, $res.edits, ($res.labels -join ', '), $sha.Substring(0, 16)))
    if (-not $res.jamo) { $problems.Add("v$($v.version): the jamo name entry was not applied") }
    if ($res.edits -ne $bytes.Count) { $problems.Add("v$($v.version): $($res.edits) of the $($bytes.Count) byte edits found") }
    if ($res.glyphs -ne @($prev.glyphs).Count) { $problems.Add("v$($v.version): $($res.glyphs) of the $(@($prev.glyphs).Count) name entry cells") }
    # each result to test (tests\oc_name_check.py); the newest also as opencross.exe
    [IO.File]::WriteAllBytes((Join-Path $outDir "opencross_$($v.version).exe"), $b)
    if ($v -eq $newest) { [IO.File]::WriteAllBytes((Join-Path $outDir 'opencross.exe'), $b) }
}
$spec.opencross_original_sha256 = $known[$known.Count - 1].original
$spec.opencross_patched_sha256 = $known[$known.Count - 1].patched
$spec.known = $known
[IO.File]::WriteAllText($specPath, (Get-SpecText), $Utf8)

$jp = @($entries | Where-Object { $_.kind -eq 'jp' }).Count; $ui = @($entries | Where-Object { $_.kind -eq 'ui' }).Count
"{0} strings ({1} Japanese menu words, {2} settings window words, the font file): {3} in v{4}, {5} only in older originals; {6} byte edits, {7} name entry cells" -f $entries.Count, $jp, $ui, $now.Count, $newest.version, $older.Count, $bytes.Count, @($prev.glyphs).Count
foreach ($line in $report) { $line }
"build\opencross\opencross.exe = v$($newest.version) patched"
"spec -> $specPath"
foreach ($p in $problems) { "!! $p" }
if ($problems.Count) { exit 1 }
