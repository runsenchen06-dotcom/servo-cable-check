# Data sources and scope

Every rule in v0.1 is traceable to the Mitsubishi HG-series servo motor
technical manual (chapter 5, wiring options; combination tables).
Printed page numbers below refer to that manual. No manual text or
drawings are reproduced in this repository - only model numbers, length
options and applicability facts.

| Data | Manual location |
|---|---|
| MR-J3ENSCBL□M-L lengths 2/5/10/20/30 m, -H 2/5/10/20/30/40/50 m, IP67 | ch.5, printed p.5-19 |
| HG-KR/HG-MR need motor-side MR-J3JSCBL03M-A1/A2-L (0.3 m) with MR-J3ENSCBL | ch.5, printed p.5-18 |
| MR-EKCBL□M-L 20/30 m, -H 20/30/40/50 m; 30/40/50 m are 4-wire, wrong parameter setting alarms AL.16 | ch.5, printed p.5-13 |
| HG-KR/HG-MR need motor-side MR-J3JCBL03M-A1/A2-L (0.3 m) with MR-EKCBL | ch.5, printed p.5-16 |
| MR-PWS1CBL□M-A1/A2-L/H (HG-MR/HG-KR power) only 2/5/10 m | ch.5, printed p.5-28 |
| MR-BKS1CBL□M-A1/A2-L/H (HG-MR/HG-KR brake) only 2/5/10 m | ch.5, printed p.5-31 |
| MR-PWCNS4 power connector kit applies to HG-SR102(4)/HG-SR152(4), wire 2-3.5 mm2 | ch.5 option table, printed p.5-7 |
| MR-PWCNS5 kit, wire 5.5-8 mm2, larger HG-SR models | ch.5 option table, printed p.5-7 |
| Amplifier combinations HG-KR43→MR-J4-40B, HG-KR73→MR-J4-70B | combination tables, ch.6 |
| Amplifier combinations HG-SR1024→MR-J4-100B4, HG-SR1524→MR-J4-200B4 | combination tables |

## Scope limits (v0.1)

- Amplifier pairing is only verified for the four motors above.
  Amplifier variant suffixes (-RJ, -GF, -RJ010, ...) are not checked.
- Cable rules are series-level for HG-KR / HG-MR / HG-SR.
- HG-SR power connector kits are only verified for HG-SR1024/HG-SR1524.
- Models not in the database are reported as "cannot be confirmed",
  never as valid. Lengths outside the manual options for a known
  family are reported as non-existent.

## Disclaimer

Independent open-source tool, not affiliated with Mitsubishi Electric.
Always confirm selections against the current official manual before
ordering or wiring.
