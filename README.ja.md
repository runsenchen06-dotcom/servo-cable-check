# servo-cable-check

**三菱HGシリーズのサーボ選定・ケーブル確認ツール——存在しない型番で
発注しないために。**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python >=3.10](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](pyproject.toml)
[![GitHub release](https://img.shields.io/github/v/release/runsenchen06-dotcom/servo-cable-check)](https://github.com/runsenchen06-dotcom/servo-cable-check/releases)
[![tests](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml/badge.svg)](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml)
[![Webツール](https://img.shields.io/badge/Web%E3%83%84%E3%83%BC%E3%83%AB-%E5%85%AC%E9%96%8B%E4%B8%AD-brightgreen.svg)](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=ja)
[![M8ven Score](https://m8ven.ai/badge/mcp/runsenchen06-dotcom/servo-cable-check)](https://m8ven.ai/mcp/runsenchen06-dotcom/servo-cable-check?s=readme)

[English](README.md) | [中文](README.zh.md) | **日本語**

Webツール（インストール不要、計算はすべてブラウザ内）：
[中文](https://runsenchen06-dotcom.github.io/servo-cable-check/) ·
[English](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=en) ·
[日本語](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=ja)

<img src="assets/screenshot.png" alt="Webツール：モータ選定とケーブル一式" width="640">

> きっかけは実話です。ある選定表に `MR-J3ENSCBL55M-H`、`65M`、`70M`
> というエンコーダケーブルが載っていました——どれも存在せず、
> マニュアルの最長は50mです。本ツールはマニュアルの定格・組合せ・ケーブル規則をコード化し、
> 対象範囲外は推測しません。

## できること

1. **モータ＋サーボアンプ選定**：負荷トルク（または出力）と必要
   回転速度を入力すると、使用可能なモータを小さい順に表示。
   トルク使用率、イナーシャ比（マニュアル推奨値との比較）付きで、
   ケーブル長を入れればケーブル一式まで選定します。
2. **負荷しか分からなくても選定可能**（Webツール）：質量、ボールねじ
   リード（またはプーリ径）、移動速度、水平/垂直を入力すると、
   トルク・負荷イナーシャ・モータ回転速度を推定して選定します。
   定速推定、安全率デフォルト1.5、前提条件は画面に明示。
3. **ケーブル選定**：モータとケーブル長から、エンコーダケーブル
   （MR/KRで必須のモータ側0.3m短ケーブル含む）、パワーケーブル
   またはコネクタセット、ブレーキケーブルまたはコネクタ、確認済み
   オプション（エンコーダコネクタ、絶対位置バッテリ）を提示。
   存在しない完成品ケーブルは明確にエラー表示（エンコーダ50m超、
   MR/KR完成品パワー/ブレーキ10m超）。モータ選択は型番・出力検索
   ＋シリーズ/電圧フィルタ付きで、78機種を1つずつ探す必要なし。
4. **型番チェック**：部品表や仕入先リストの型番を確認。
   `MR-J3ENSCBL55M-H` → *存在しません。2/5/10/20/30/40/50mのみ*。
5. **発注リストをワンクリックコピー**（Webツール）：モータ＋
   サーボアンプ＋ケーブル一式をテキストでコピーし、購買や仕入先へ
   そのまま貼れます。サーボアンプの制御方式は切替可能で、Bタイプ
   （SSCNET光ファイバ、三菱モーションコントローラ）かAタイプ
   （パルス列／アナログ指令）を選ぶと、結果と発注リストがその
   タイプの型番になります。コントローラからサーボアンプまでの距離と
   台数を入力すれば、SSCNET光ファイバ（MR-J3BUS、1区間最大50m）
   もあわせて選定します。
6. **MCPサーバ**：Codex / Claude Code等のMCPクライアントが選定と
   確認を直接呼び出せます。型番の捏造防止に。
7. **Webツールは中・英・日3言語**、インストール不要：
   <https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=ja>
   （ソースは `web/index.html`、ビルド不要、トラッキングなし、
   入力は端末外に出ません）。モバイル画面：
   [assets/screenshot-mobile.png](assets/screenshot-mobile.png)。

## 対象範囲（v0.5.0）

対象：

- 全78機種：HG-MR（5）、HG-KR（5）、HG-SR（20、200V/400V）、
  HG-JR（48、1000/1500/3000 r/min、200V/400V）。
- MR-J4サーボアンプ：同容量のAタイプ（パルス列／アナログ指令）、
  Bタイプ（SSCNET光ファイバ）、GFタイプ。100VのA1/B1はHG-MR/KR
  小容量のみ、400VのB4/GF4、大容量DUドライブユニットを含む。
  GFタイプにDUと400V 70枠はありません。Webツール、CLI
  （`--amplifier-type`）、MCP（`amplifier_type`）でA/Bを切替でき、
  結果と発注リストは選択したタイプの型番で表示します。SSCNET
  光ファイバはBタイプのみ使用します。
- エンコーダ／パワー／ブレーキケーブル、コネクタキット、SSCNET
  光ファイバ。定格、推奨サーボアンプ、推奨負荷イナーシャ比、
  ケーブル区分はすべてマニュアル確認済み。詳細は
  [docs/data-sources.md](docs/data-sources.md)。

対象外：

- HG-RR／HG-UR／HG-AKモータ。
- MR-JEサーボアンプ、MR-J5サーボアンプ。
- バッテリセット `MR-BAT6V1SET`（本マニュアルに記載なし。
  確認済みは `MR-BAT6V1BJ` のみ）。

選定は定格トルク（連続）と定格回転速度のみ確認します。最大
トルク、負荷率、回生エネルギーは実際のモーションプロファイルで
別途確認してください。範囲外は「確認できません」と返し、
推測しません。

## インストール

PyPI未公開です。GitHubから、またはクローンしてインストール：

```bash
pip install git+https://github.com/runsenchen06-dotcom/servo-cable-check.git
# または：
git clone https://github.com/runsenchen06-dotcom/servo-cable-check.git
cd servo-cable-check && pip install .
```

## CLI

```bash
# 負荷からモータ＋サーボアンプ＋ケーブルを選定
servo-cable-check select-motor --torque 2 --speed 3000 --voltage 200V \
    --brake --distance 8 --inertia 0.001
#   HG-JR73B + MR-J4-70B (200V, 750 W, 2.4 N·m @ 3000 r/min, ...)
#     encoder cable: MR-J3ENSCBL10M-H  (IP67)
#     motor power cable: self-fabricated + MR-PWCNS4 connector kit ...

# 出力から選定：トルク [N·m] = 9550 x 出力 [kW] / 回転速度 [r/min]
servo-cable-check select-motor --power-kw 0.75 --speed 3000 --series HG-KR

# 既知モータのケーブル確認
servo-cable-check select --motor HG-KR73BJK --amplifier MR-J4-70B \
    --distance 48 --brake
#   encoder cable: MR-J3ENSCBL50M-H  (IP67)
#   encoder cable (motor side, 0.3 m): MR-J3JSCBL03M-A1-L
#   WARNING: Finished power/brake cables ... only go up to 10 m ...

servo-cable-check check-model MR-J3ENSCBL55M-H
#   ERROR: MR-J3ENSCBL55M-H does not exist: MR-J3ENSCBL-H is only made
#          in 2/5/10/20/30/40/50 m.
```

`--json` で機械可読出力。選定や型番が不正な場合は終了コードが
非ゼロになるため、CIで部品表のチェックにも使えます。

## MCPサーバ（Codex / Claude Code）

```bash
servo-cable-mcp   # stdio MCPサーバ、依存なし
```

Codexの `config.toml`：

```toml
[mcp_servers.servo-cable-check]
command = "servo-cable-mcp"
```

ツール：`check_servo_cable_selection`、`check_cable_model`、
`select_servo_motor`。

## Python API

```python
from servo_cable_check import check_selection, check_cable_model, select_motor

r = select_motor(load_torque_nm=7.0, required_speed_rpm=2000,
                 voltage_class="400V", brake=True, distance_m=30)
print(r.candidates[0]["motor"], r.candidates[0]["amplifier"])
# HG-SR1524B MR-J4-200B4、ケーブルは r.candidates[0]["cables"]

r = check_selection("HG-SR1524B", "MR-J4-200B4", distance_m=50, brake=True)
assert r.ok
assert not check_cable_model("MR-PWS1CBL20M-A1-H").ok  # 2/5/10mのみ
```

## よくある質問

**なぜエンコーダケーブルは50mまでなのですか？**
マニュアルの最長が50mだからです（`MR-J3ENSCBL□M-H`：
2/5/10/20/30/40/50m）。それ以上は、物理的に作れても仕様外です。
配線を短くするかサーボアンプを近づけてください。50m以内なら
エンコーダコネクタセットで自作も可能です。

**なぜHG-MR/HG-KRの完成品パワー/ブレーキケーブルは2/5/10mだけ
なのですか？**
マニュアルにその3種類しかありません（`MR-PWS1CBL`、`MR-BKS1CBL`）。
それ以上は中継短ケーブル/コネクタセットを使って自作してください
（線径と電圧降下に注意）。本ツールは20m完成品のような存在しない
型番を作らず、明確に警告します。

**MR-J4-BとAタイプ、どちらを選ぶ？**
BはSSCNET III/H光ファイバネットワークタイプで、三菱のモーション
コントローラが必要です。パルス列/アナログ指令のコントローラなら
同容量Aタイプ（`MR-J4-□A`）を注文してください。本ツールは標準の
B組合せを表示し、すべての結果にこの注意を付けます。

**「確認できません」とはどういう意味ですか？**
その型番が本ツールのマニュアル確認済み範囲外という意味です。
存在するかどうかは分からず、推測しません。既知シリーズで長さが
不正な場合は「存在しません」と表示し、有効な長さを列挙します。

**選定で最大トルクは確認しますか？**
しません。定格トルク（連続）と定格回転速度、イナーシャ入力時は
イナーシャ比を確認します。最大トルク、負荷率、回生エネルギー、
重力による不平衡トルクは、実際のモーションプロファイルで別途
計算してください。

**バッテリ `MR-BAT6V1SET` は？**
本ツールの根拠であるHGマニュアルにこのセットの記載はなく、
確認済みは `MR-BAT6V1BJ`（＋中継ケーブル `MR-BT6VCBL03M`）のみ
のため、「確認できません」と表示します。注文前に最新の公式
マニュアルを確認してください。

## テスト

```bash
python -m unittest discover -s tests -v
```

## 免責事項

独立したオープンソースツールであり、三菱電機とは関係ありません。
注文・配線前に必ず最新の公式マニュアルで確認してください。
MITライセンス。
