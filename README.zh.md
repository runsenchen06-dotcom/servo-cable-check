# servo-cable-check

**三菱 HG 系列伺服选型与电缆校验器——专治不存在的型号，下单前先查一遍。**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python >=3.10](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](pyproject.toml)
[![GitHub release](https://img.shields.io/github/v/release/runsenchen06-dotcom/servo-cable-check)](https://github.com/runsenchen06-dotcom/servo-cable-check/releases)
[![tests](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml/badge.svg)](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml)
[![网页版](https://img.shields.io/badge/%E7%BD%91%E9%A1%B5%E7%89%88-%E5%9C%A8%E7%BA%BF-brightgreen.svg)](https://runsenchen06-dotcom.github.io/servo-cable-check/)
[![M8ven Score](https://m8ven.ai/badge/mcp/runsenchen06-dotcom/servo-cable-check)](https://m8ven.ai/mcp/runsenchen06-dotcom/servo-cable-check?s=readme)

[English](README.md) | **中文** | [日本語](README.ja.md)

网页版（免安装，全在浏览器本地算）：
[中文](https://runsenchen06-dotcom.github.io/servo-cable-check/) ·
[English](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=en) ·
[日本語](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=ja)

<img src="assets/screenshot.png" alt="网页版：选型结果与整套线缆" width="640">

> 来历是真的：以前一份选型表里写着 `MR-J3ENSCBL55M-H`、`65M`、`70M`
> 编码器线——这些型号根本不存在，手册里最长只有 50 米。这个工具把手册里的额定值、组合和线缆规则写成代码，
> 范围外的一律不猜。

## 能干什么

1. **帮我选电机+放大器**：填负载转矩（或功率）和需要转速，够用的
   电机从小到大排好，带转矩利用率、惯量比（对照手册推荐值），
   填了走线距离还把整套对应线缆一起配出来。
2. **只知道负载也能选**（网页版）：填重量、丝杆导程（或皮带轮
   直径）、移动速度、水平/垂直，自动估算转矩、负载惯量和电机
   转速再选型。匀速估算、裕量默认 1.5，假设都摆在页面上。
3. **配线缆**：给定电机和走线距离，给编码器线（MR/KR 必须配的
   0.3 米电机侧短线也算上）、动力线或接头组件、抱闸线或接头、
   附件（编码器接头、绝对位置电池）；没有这种成品线就明确报错
   （编码器线超 50 米、MR/KR 成品动力/抱闸线超 10 米）。选电机
   可以搜型号/功率、按系列和电压筛选，不用 78 台一个一个翻。
4. **查型号防假**：把 BOM 或供应商给的型号粘进来查，
   `MR-J3ENSCBL55M-H` → *不存在，只有 2/5/10/20/30/40/50 米*。
5. **一键复制订货清单**（网页版）：电机+放大器+整套线缆复制成
   文本，直接粘给采购或供应商。放大器控制方式可切换：B 型
   （SSCNET 光纤，三菱运动控制器）或 A 型（脉冲/模拟量），结果
   和订货清单按选的类型出型号。填上控制器到
   放大器的距离和台数，SSCNET 光纤（MR-J3BUS，单段最长 50 米）
   也一起配出来。
6. **MCP 服务器**：让 Codex / Claude Code 等 MCP 客户端直接调用
   选型和校验，不再凭空猜型号。
7. **网页版中英日三语**，免安装：
   <https://runsenchen06-dotcom.github.io/servo-cable-check/>
   （源码 `web/index.html`，无构建步骤、无追踪，输入不出你的设备）。
   手机版截图：[assets/screenshot-mobile.png](assets/screenshot-mobile.png)。

## 范围（v0.5.0）

包含：

- 78 台电机：HG-MR（5）、HG-KR（5）、HG-SR（20，200V 和 400V）、
  HG-JR（48，1000/1500/3000 转，200V 和 400V）。
- MR-J4 放大器：同容量 A 型（脉冲·模拟量）、B 型（SSCNET 光纤）、
  GF 型，含 100V 的 A1/B1（只有 MR/KR 小容量）、400V 的 B4/GF4、
  大功率 DU 驱动单元；GF 型没有 DU 和 400V 70 档。网页、命令行
  （`--amplifier-type`）、MCP（`amplifier_type`）都能选 A/B，
  结果和订货清单按选的类型出型号；SSCNET 光纤只有 B 型用。
- 编码器线、动力线、抱闸线、接头组件和 SSCNET 光纤。额定值、
  推荐放大器、推荐负载惯量比、线缆分组，全部手册核对，见
  [docs/data-sources.md](docs/data-sources.md)。

不包含：

- HG-RR / HG-UR / HG-AK 电机。
- MR-JE 放大器、MR-J5 放大器。
- 电池套装 `MR-BAT6V1SET`（本手册未收录，只核到 `MR-BAT6V1BJ`）。

选型只查额定转矩（连续）和额定转速。峰值转矩、负载率、再生
能量还要按真实运动曲线另算。范围外一律报"无法确认"，不猜。

## 安装

还没上 PyPI。从 GitHub 装，或克隆下来装：

```bash
pip install git+https://github.com/runsenchen06-dotcom/servo-cable-check.git
# 或：
git clone https://github.com/runsenchen06-dotcom/servo-cable-check.git
cd servo-cable-check && pip install .
```

## 命令行

```bash
# 按负载选电机+放大器+线缆
servo-cable-check select-motor --torque 2 --speed 3000 --voltage 200V \
    --brake --distance 8 --inertia 0.001
#   HG-JR73B + MR-J4-70B (200V, 750 W, 2.4 N·m @ 3000 r/min, ...)
#     encoder cable: MR-J3ENSCBL10M-H  (IP67)
#     motor power cable: self-fabricated + MR-PWCNS4 connector kit ...

# 按功率选：转矩 [N·m] = 9550 x 功率 [kW] / 转速 [r/min]
servo-cable-check select-motor --power-kw 0.75 --speed 3000 --series HG-KR

# 已有电机，查线缆
servo-cable-check select --motor HG-KR73BJK --amplifier MR-J4-70B \
    --distance 48 --brake
#   encoder cable: MR-J3ENSCBL50M-H  (IP67)
#   encoder cable (motor side, 0.3 m): MR-J3JSCBL03M-A1-L
#   WARNING: Finished power/brake cables ... only go up to 10 m ...

servo-cable-check check-model MR-J3ENSCBL55M-H
#   ERROR: MR-J3ENSCBL55M-H does not exist: MR-J3ENSCBL-H is only made
#          in 2/5/10/20/30/40/50 m.
```

加 `--json` 出机器可读结果。选型或型号不成立时退出码非零，可以
挂在 CI 里拦 BOM。

## MCP 服务器（Codex / Claude Code）

```bash
servo-cable-mcp   # stdio MCP 服务器，零依赖
```

Codex 的 `config.toml`：

```toml
[mcp_servers.servo-cable-check]
command = "servo-cable-mcp"
```

工具：`check_servo_cable_selection`、`check_cable_model`、
`select_servo_motor`。

## Python 接口

```python
from servo_cable_check import check_selection, check_cable_model, select_motor

r = select_motor(load_torque_nm=7.0, required_speed_rpm=2000,
                 voltage_class="400V", brake=True, distance_m=30)
print(r.candidates[0]["motor"], r.candidates[0]["amplifier"])
# HG-SR1524B MR-J4-200B4，线缆在 r.candidates[0]["cables"]

r = check_selection("HG-SR1524B", "MR-J4-200B4", distance_m=50, brake=True)
assert r.ok
assert not check_cable_model("MR-PWS1CBL20M-A1-H").ok  # 只有 2/5/10 米
```

## 常见问题

**为什么编码器线最长只有 50 米？**
手册里最长的就是 50 米（`MR-J3ENSCBL□M-H`：2/5/10/20/30/40/50 米）。
再长就是超规格，哪怕有人能把线做出来。缩短走线或把放大器挪近；
50 米以内也可以用编码器接头组件自制。

**为什么 MR/KR 成品动力线、抱闸线只有 2/5/10 米？**
手册只列了这三档（`MR-PWS1CBL`、`MR-BKS1CBL`）。更长就自制
（注意线径和压降），配中继短线/接头组件。工具会明确提醒，
不会给你编一根 20 米成品线。

**MR-J4-B 和 A 型选哪个？**
B 型是 SSCNET III/H 光纤网络型，要配三菱运动控制器。你的控制器
是脉冲/模拟量输出的，选同容量 A 型（`MR-J4-□A`）。工具默认给
B 型标准组合，每条结果都带这个提醒。

**"无法确认"是什么意思？**
这个型号不在本工具手册核过的范围内，可能存在也可能不存在，
工具不猜。已知系列但长度不对的，报的是"不存在"，并列出合法长度。

**选型查峰值转矩吗？**
不查。只查额定转矩（连续）和额定转速，填了惯量还查惯量比。
峰值转矩、负载率、再生能量、重力不平衡转矩，要按真实运动曲线另算。

**电池 `MR-BAT6V1SET` 呢？**
本工具依据的 HG 手册里没有这个套装，只核到 `MR-BAT6V1BJ`
（加中继线 `MR-BT6VCBL03M`），所以报无法确认。下单前查现行官方手册。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 免责声明

独立开源工具，与三菱电机无关。下单、接线前务必对照现行官方手册
确认。MIT 许可。
