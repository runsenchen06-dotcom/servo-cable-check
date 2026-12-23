# Data sources and scope

Every rule in v0.3 is traceable to the Mitsubishi HG-series servo
motor technical manual, Vol.3 (HG-MR/HG-KR/HG-SR/HG-JR/HG-RR/HG-UR/
HG-AK). Printed page numbers below refer to that manual. No manual
text or drawings are reproduced in this repository - only model
numbers, ratings, length options and applicability facts.

## Motors (78 models)

| Data | Manual location |
|---|---|
| HG-MR/HG-KR combinations (10/20/40/70 size amplifiers) | ch.6, printed p.6-2 |
| HG-MR/HG-KR ratings, inertia, recommended inertia ratio | ch.6, printed p.6-3 |
| HG-SR combinations, 200 V / 400 V | ch.7, printed p.7-2 / p.7-3 |
| HG-SR ratings (1000/2000 r/min, 200 V), inertia ratio | ch.7, printed p.7-4 |
| HG-SR ratings (400 V), inertia ratio | ch.7, printed p.7-5 |
| HG-JR combinations 3000/1500/1000 r/min, 200 V | ch.8, printed p.8-2..p.8-5 |
| HG-JR combinations 3000/1500/1000 r/min, 400 V | ch.8, printed p.8-6..p.8-8 |
| HG-JR ratings 3000 r/min 200 V / 400 V | ch.8, printed p.8-9 / p.8-12 |
| HG-JR ratings 1500 r/min 200 V / 400 V | ch.8, printed p.8-10 / p.8-13 |
| HG-JR ratings 1000 r/min 200 V / 400 V | ch.8, printed p.8-11 / p.8-14 |
| No brake variant: HG-JR 1500 r/min from 22 kW, 1000 r/min from 15 kW | ch.8, printed p.8-1 |
| HG-JR353(4) standard rating 3.3 kW / 10.5 N·m; 3.5 kW / 11.1 N·m and 400% max torque need the one-size-larger amplifier | ch.8, printed p.8-9, p.8-12, note 8 p.8-15 |

Recommended amplifier = standard combination, B type shown; A/GF
types of the same capacity are listed in the same tables and accepted.
100 V "1" variants for HG-MR/HG-KR are listed on p.6-2. Variant
suffixes (-RJ, -RJ010, ...) are not checked.

## Cables and accessories (chapter 5)

| Data | Manual location |
|---|---|
| Option list: every cable/kit below with applicable motors | ch.5, printed p.5-5..p.5-10 |
| MR-J3ENCBL□M-A1/A2-L/H direct encoder cable (HG-MR/HG-KR), 2/5/10 m | printed p.5-12 |
| MR-EKCBL□M-L 20/30 m, -H 20/30/40/50 m; 30/40/50 m are 4-wire, wrong parameter setting alarms AL.16 | printed p.5-13 |
| MR-ECNM encoder connector kit (self-fabricated EKCBL type) | printed p.5-16 |
| HG-MR/HG-KR need MR-J3JCBL03M-A1/A2-L (0.3 m) with MR-EKCBL | printed p.5-16 |
| HG-MR/HG-KR need MR-J3JSCBL03M-A1/A2-L (0.3 m) with MR-J3ENSCBL | printed p.5-18 |
| MR-J3ENSCBL□M-L 2/5/10/20/30 m, -H 2/5/10/20/30/40/50 m, IP67 (HG-MR/KR/SR, HG-JR53(4)-903(4)) | printed p.5-19 |
| MR-J3SCNS / MR-ENCNS2 (+ angle A variants) encoder connector kits | printed p.5-22 |
| MR-ENECBL□M-H-MTH 2/5/10/20/30/40/50 m for large HG-JR (701M(4) up, 601(4) up); MR-ENECNS kit | printed p.5-22, p.5-25 |
| Absolute-position battery MR-BAT6V1BJ, relay cable MR-BT6VCBL03M | printed p.5-25; connection diagrams p.5-2, p.5-3 |
| MR-PWS1CBL□M-A1/A2-L/H (HG-MR/HG-KR power) only 2/5/10 m; MR-PWS2CBL03M relay stub | printed p.5-28 |
| MR-BKS1CBL□M-A1/A2-L/H (HG-MR/HG-KR brake) only 2/5/10 m; MR-BKS2CBL03M relay stub | printed p.5-31 |
| MR-PWCNS4 / MR-PWCNS5 power connector kits + motor groups + wire sizes | printed p.5-7 |
| MR-PWCNS3 power connector kit + motor groups + wire size | printed p.5-8 |
| MR-BKCNS1/1A/2/2A brake connector kits (HG-SR, HG-JR53(4)-903(4)) | printed p.5-8, p.5-9 |
| MR-BKCN brake connector kit (HG-JR701M(4)-15K1M(4), HG-JR601(4)-12K1(4)) | printed p.5-9 |
| MR-PWCNF cooling-fan connector kit (large HG-JR, terminal box) | printed p.5-10 |
| Large HG-JR power wiring goes to a terminal box; no power connector kit listed | printed p.5-3, p.5-10 |

Correction vs v0.1: HG-SR brake is a separate connector
(MR-BKCNS1 family), not combined with the power connector.

## Scope limits (v0.3)

- HG-RR / HG-UR / HG-AK are in the manual but not yet encoded.
- Selection checks rated (continuous) torque and rated speed only;
  peak torque, duty, regeneration and unbalanced (gravity) torque
  still need a motion-profile calculation.
- The absolute-position battery set MR-BAT6V1SET is not listed in
  this manual (only MR-BAT6V1BJ), so it reports "cannot be
  confirmed" here.
- Models not in the database are reported as "cannot be confirmed",
  never as valid. Lengths outside the manual options for a known
  family are reported as non-existent.

## Disclaimer

Independent open-source tool, not affiliated with Mitsubishi Electric.
Always confirm selections against the current official manual before
ordering or wiring.
