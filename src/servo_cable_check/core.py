"""Deterministic Mitsubishi HG-series servo selection and cable checks.

Data scope (v0.5.0): every HG-MR / HG-KR / HG-SR / HG-JR motor in the
HG-series technical manual (Vol.3), with ratings, recommended MR-J4
amplifier, recommended load inertia ratio, and the corresponding
encoder / power / brake cables and connector kits from chapter 5.
Printed page numbers are cited in docs/data-sources.md.

NOT in scope: HG-RR / HG-UR / HG-AK motors, MR-JE amplifiers,
MR-J5 amplifiers, and the MR-BAT6V1SET battery set (not listed in
this manual). Selection checks rated torque and rated speed only;
peak torque, duty cycle and regenerative energy need a separate
motion-profile calculation.

Anything outside this scope returns "cannot be confirmed" instead of
guessing. That is the point of the tool: part numbers must not be
hallucinated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# --- Verified motor data -------------------------------------------------
# base model -> ratings and cable group. Inertia in x10^-4 kg*m^2 as
# printed in the manual. brake_inertia_1e4 is None where the manual
# offers no brake variant. Sources: specs p.6-3, p.7-4, p.7-5,
# p.8-9..p.8-14; combinations p.6-2, p.7-2, p.7-3, p.8-2..p.8-8;
# cable groups ch.5 option table p.5-5..p.5-10.
MOTORS = {
    'HG-MR053': {'series': 'HG-MR', 'amplifier': 'MR-J4-10B', 'voltage': '200V', 'output_w': 50, 'rated_torque_nm': 0.16, 'max_torque_nm': 0.48, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.0162, 'brake_inertia_1e4': 0.0224, 'inertia_ratio_limit': 35, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-KR053': {'series': 'HG-KR', 'amplifier': 'MR-J4-10B', 'voltage': '200V', 'output_w': 50, 'rated_torque_nm': 0.16, 'max_torque_nm': 0.56, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.045, 'brake_inertia_1e4': 0.0472, 'inertia_ratio_limit': 17, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-MR13': {'series': 'HG-MR', 'amplifier': 'MR-J4-10B', 'voltage': '200V', 'output_w': 100, 'rated_torque_nm': 0.32, 'max_torque_nm': 0.95, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.03, 'brake_inertia_1e4': 0.0362, 'inertia_ratio_limit': 32, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-KR13': {'series': 'HG-KR', 'amplifier': 'MR-J4-10B', 'voltage': '200V', 'output_w': 100, 'rated_torque_nm': 0.32, 'max_torque_nm': 1.1, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.0777, 'brake_inertia_1e4': 0.0837, 'inertia_ratio_limit': 17, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-MR23': {'series': 'HG-MR', 'amplifier': 'MR-J4-20B', 'voltage': '200V', 'output_w': 200, 'rated_torque_nm': 0.64, 'max_torque_nm': 1.9, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.0865, 'brake_inertia_1e4': 0.109, 'inertia_ratio_limit': 32, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-KR23': {'series': 'HG-KR', 'amplifier': 'MR-J4-20B', 'voltage': '200V', 'output_w': 200, 'rated_torque_nm': 0.64, 'max_torque_nm': 2.2, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.221, 'brake_inertia_1e4': 0.243, 'inertia_ratio_limit': 26, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-MR43': {'series': 'HG-MR', 'amplifier': 'MR-J4-40B', 'voltage': '200V', 'output_w': 400, 'rated_torque_nm': 1.3, 'max_torque_nm': 3.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.142, 'brake_inertia_1e4': 0.164, 'inertia_ratio_limit': 32, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-KR43': {'series': 'HG-KR', 'amplifier': 'MR-J4-40B', 'voltage': '200V', 'output_w': 400, 'rated_torque_nm': 1.3, 'max_torque_nm': 4.5, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.371, 'brake_inertia_1e4': 0.393, 'inertia_ratio_limit': 25, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-MR73': {'series': 'HG-MR', 'amplifier': 'MR-J4-70B', 'voltage': '200V', 'output_w': 750, 'rated_torque_nm': 2.4, 'max_torque_nm': 7.2, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 0.586, 'brake_inertia_1e4': 0.694, 'inertia_ratio_limit': 32, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-KR73': {'series': 'HG-KR', 'amplifier': 'MR-J4-70B', 'voltage': '200V', 'output_w': 750, 'rated_torque_nm': 2.4, 'max_torque_nm': 8.4, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 1.26, 'brake_inertia_1e4': 1.37, 'inertia_ratio_limit': 17, 'encoder': 'j3ens', 'power_kit': None, 'brake_kit': None, 'brake_available': True},
    'HG-SR51': {'series': 'HG-SR', 'amplifier': 'MR-J4-60B', 'voltage': '200V', 'output_w': 500, 'rated_torque_nm': 4.8, 'max_torque_nm': 14.3, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 11.6, 'brake_inertia_1e4': 13.8, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR81': {'series': 'HG-SR', 'amplifier': 'MR-J4-100B', 'voltage': '200V', 'output_w': 850, 'rated_torque_nm': 8.1, 'max_torque_nm': 24.4, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 16.0, 'brake_inertia_1e4': 18.2, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR121': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 1200, 'rated_torque_nm': 11.5, 'max_torque_nm': 34.4, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 46.8, 'brake_inertia_1e4': 56.5, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR201': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 2000, 'rated_torque_nm': 19.1, 'max_torque_nm': 57.3, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 78.6, 'brake_inertia_1e4': 88.2, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR301': {'series': 'HG-SR', 'amplifier': 'MR-J4-350B', 'voltage': '200V', 'output_w': 3000, 'rated_torque_nm': 28.6, 'max_torque_nm': 85.9, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 99.7, 'brake_inertia_1e4': 109, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR421': {'series': 'HG-SR', 'amplifier': 'MR-J4-500B', 'voltage': '200V', 'output_w': 4200, 'rated_torque_nm': 40.1, 'max_torque_nm': 120, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 151, 'brake_inertia_1e4': 161, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR52': {'series': 'HG-SR', 'amplifier': 'MR-J4-60B', 'voltage': '200V', 'output_w': 500, 'rated_torque_nm': 2.4, 'max_torque_nm': 7.2, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 7.26, 'brake_inertia_1e4': 9.48, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR102': {'series': 'HG-SR', 'amplifier': 'MR-J4-100B', 'voltage': '200V', 'output_w': 1000, 'rated_torque_nm': 4.8, 'max_torque_nm': 14.3, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 11.6, 'brake_inertia_1e4': 13.8, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR152': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 1500, 'rated_torque_nm': 7.2, 'max_torque_nm': 21.5, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 16.0, 'brake_inertia_1e4': 18.2, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR202': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 2000, 'rated_torque_nm': 9.5, 'max_torque_nm': 28.6, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 46.8, 'brake_inertia_1e4': 56.5, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR352': {'series': 'HG-SR', 'amplifier': 'MR-J4-350B', 'voltage': '200V', 'output_w': 3500, 'rated_torque_nm': 16.7, 'max_torque_nm': 50.1, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 78.6, 'brake_inertia_1e4': 88.2, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR502': {'series': 'HG-SR', 'amplifier': 'MR-J4-500B', 'voltage': '200V', 'output_w': 5000, 'rated_torque_nm': 23.9, 'max_torque_nm': 71.6, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 99.7, 'brake_inertia_1e4': 109, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR702': {'series': 'HG-SR', 'amplifier': 'MR-J4-700B', 'voltage': '200V', 'output_w': 7000, 'rated_torque_nm': 33.4, 'max_torque_nm': 100, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 151, 'brake_inertia_1e4': 161, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR524': {'series': 'HG-SR', 'amplifier': 'MR-J4-60B4', 'voltage': '400V', 'output_w': 500, 'rated_torque_nm': 2.4, 'max_torque_nm': 7.2, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 7.26, 'brake_inertia_1e4': 9.48, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR1024': {'series': 'HG-SR', 'amplifier': 'MR-J4-100B4', 'voltage': '400V', 'output_w': 1000, 'rated_torque_nm': 4.8, 'max_torque_nm': 14.3, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 11.6, 'brake_inertia_1e4': 13.8, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR1524': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B4', 'voltage': '400V', 'output_w': 1500, 'rated_torque_nm': 7.2, 'max_torque_nm': 21.5, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 16.0, 'brake_inertia_1e4': 18.2, 'inertia_ratio_limit': 17, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR2024': {'series': 'HG-SR', 'amplifier': 'MR-J4-200B4', 'voltage': '400V', 'output_w': 2000, 'rated_torque_nm': 9.5, 'max_torque_nm': 28.6, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 46.8, 'brake_inertia_1e4': 56.5, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR3524': {'series': 'HG-SR', 'amplifier': 'MR-J4-350B4', 'voltage': '400V', 'output_w': 3500, 'rated_torque_nm': 16.7, 'max_torque_nm': 50.1, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 78.6, 'brake_inertia_1e4': 88.2, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR5024': {'series': 'HG-SR', 'amplifier': 'MR-J4-500B4', 'voltage': '400V', 'output_w': 5000, 'rated_torque_nm': 23.9, 'max_torque_nm': 71.6, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 99.7, 'brake_inertia_1e4': 109, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-SR7024': {'series': 'HG-SR', 'amplifier': 'MR-J4-700B4', 'voltage': '400V', 'output_w': 7000, 'rated_torque_nm': 33.4, 'max_torque_nm': 100, 'rated_speed_rpm': 2000, 'max_speed_rpm': 3000, 'inertia_1e4': 151, 'brake_inertia_1e4': 161, 'inertia_ratio_limit': 15, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR53': {'series': 'HG-JR', 'amplifier': 'MR-J4-60B', 'voltage': '200V', 'output_w': 500, 'rated_torque_nm': 1.6, 'max_torque_nm': 4.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 1.52, 'brake_inertia_1e4': 2.02, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR534': {'series': 'HG-JR', 'amplifier': 'MR-J4-60B4', 'voltage': '400V', 'output_w': 500, 'rated_torque_nm': 1.6, 'max_torque_nm': 4.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 1.52, 'brake_inertia_1e4': 2.02, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR73': {'series': 'HG-JR', 'amplifier': 'MR-J4-70B', 'voltage': '200V', 'output_w': 750, 'rated_torque_nm': 2.4, 'max_torque_nm': 7.2, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 2.09, 'brake_inertia_1e4': 2.59, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR734': {'series': 'HG-JR', 'amplifier': 'MR-J4-100B4', 'voltage': '400V', 'output_w': 750, 'rated_torque_nm': 2.4, 'max_torque_nm': 7.2, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 2.09, 'brake_inertia_1e4': 2.59, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR103': {'series': 'HG-JR', 'amplifier': 'MR-J4-100B', 'voltage': '200V', 'output_w': 1000, 'rated_torque_nm': 3.2, 'max_torque_nm': 9.6, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 2.65, 'brake_inertia_1e4': 3.15, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR1034': {'series': 'HG-JR', 'amplifier': 'MR-J4-100B4', 'voltage': '400V', 'output_w': 1000, 'rated_torque_nm': 3.2, 'max_torque_nm': 9.6, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 2.65, 'brake_inertia_1e4': 3.15, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR153': {'series': 'HG-JR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 1500, 'rated_torque_nm': 4.8, 'max_torque_nm': 14.3, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 3.79, 'brake_inertia_1e4': 4.29, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR1534': {'series': 'HG-JR', 'amplifier': 'MR-J4-200B4', 'voltage': '400V', 'output_w': 1500, 'rated_torque_nm': 4.8, 'max_torque_nm': 14.3, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 3.79, 'brake_inertia_1e4': 4.29, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR203': {'series': 'HG-JR', 'amplifier': 'MR-J4-200B', 'voltage': '200V', 'output_w': 2000, 'rated_torque_nm': 6.4, 'max_torque_nm': 19.1, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 4.92, 'brake_inertia_1e4': 5.42, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR2034': {'series': 'HG-JR', 'amplifier': 'MR-J4-200B4', 'voltage': '400V', 'output_w': 2000, 'rated_torque_nm': 6.4, 'max_torque_nm': 19.1, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 4.92, 'brake_inertia_1e4': 5.42, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR353': {'series': 'HG-JR', 'amplifier': 'MR-J4-350B', 'voltage': '200V', 'output_w': 3300, 'rated_torque_nm': 10.5, 'max_torque_nm': 32.0, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 13.2, 'brake_inertia_1e4': 15.4, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR3534': {'series': 'HG-JR', 'amplifier': 'MR-J4-350B4', 'voltage': '400V', 'output_w': 3300, 'rated_torque_nm': 10.5, 'max_torque_nm': 32.0, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 13.2, 'brake_inertia_1e4': 15.4, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR503': {'series': 'HG-JR', 'amplifier': 'MR-J4-500B', 'voltage': '200V', 'output_w': 5000, 'rated_torque_nm': 15.9, 'max_torque_nm': 47.7, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 19.0, 'brake_inertia_1e4': 21.2, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS5', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR5034': {'series': 'HG-JR', 'amplifier': 'MR-J4-500B4', 'voltage': '400V', 'output_w': 5000, 'rated_torque_nm': 15.9, 'max_torque_nm': 47.7, 'rated_speed_rpm': 3000, 'max_speed_rpm': 6000, 'inertia_1e4': 19.0, 'brake_inertia_1e4': 21.2, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS4', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR703': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B', 'voltage': '200V', 'output_w': 7000, 'rated_torque_nm': 22.3, 'max_torque_nm': 66.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 5000, 'inertia_1e4': 43.3, 'brake_inertia_1e4': 52.9, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR7034': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B4', 'voltage': '400V', 'output_w': 7000, 'rated_torque_nm': 22.3, 'max_torque_nm': 66.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 5000, 'inertia_1e4': 43.3, 'brake_inertia_1e4': 52.9, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR903': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB', 'voltage': '200V', 'output_w': 9000, 'rated_torque_nm': 28.6, 'max_torque_nm': 85.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 5000, 'inertia_1e4': 55.8, 'brake_inertia_1e4': 65.4, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR9034': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB4', 'voltage': '400V', 'output_w': 9000, 'rated_torque_nm': 28.6, 'max_torque_nm': 85.8, 'rated_speed_rpm': 3000, 'max_speed_rpm': 5000, 'inertia_1e4': 55.8, 'brake_inertia_1e4': 65.4, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'j3ens', 'brake_kit': 'MR-BKCNS1', 'brake_available': True},
    'HG-JR701M': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B', 'voltage': '200V', 'output_w': 7000, 'rated_torque_nm': 44.6, 'max_torque_nm': 134, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 176, 'brake_inertia_1e4': 196, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR701M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B4', 'voltage': '400V', 'output_w': 7000, 'rated_torque_nm': 44.6, 'max_torque_nm': 134, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 176, 'brake_inertia_1e4': 196, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR11K1M': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB', 'voltage': '200V', 'output_w': 11000, 'rated_torque_nm': 70.0, 'max_torque_nm': 210, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 220, 'brake_inertia_1e4': 240, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR11K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB4', 'voltage': '400V', 'output_w': 11000, 'rated_torque_nm': 70.0, 'max_torque_nm': 210, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 220, 'brake_inertia_1e4': 240, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR15K1M': {'series': 'HG-JR', 'amplifier': 'MR-J4-15KB', 'voltage': '200V', 'output_w': 15000, 'rated_torque_nm': 95.5, 'max_torque_nm': 286, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 315, 'brake_inertia_1e4': 336, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR15K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-15KB4', 'voltage': '400V', 'output_w': 15000, 'rated_torque_nm': 95.5, 'max_torque_nm': 286, 'rated_speed_rpm': 1500, 'max_speed_rpm': 3000, 'inertia_1e4': 315, 'brake_inertia_1e4': 336, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR22K1M': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB', 'voltage': '200V', 'output_w': 22000, 'rated_torque_nm': 140, 'max_torque_nm': 420, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 489, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR22K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB4', 'voltage': '400V', 'output_w': 22000, 'rated_torque_nm': 140, 'max_torque_nm': 420, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 489, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR30K1M': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU30KB', 'voltage': '200V', 'output_w': 30000, 'rated_torque_nm': 191, 'max_torque_nm': 573, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 627, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR30K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU30KB4', 'voltage': '400V', 'output_w': 30000, 'rated_torque_nm': 191, 'max_torque_nm': 573, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 627, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR37K1M': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU37KB', 'voltage': '200V', 'output_w': 37000, 'rated_torque_nm': 236, 'max_torque_nm': 707, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 764, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR37K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU37KB4', 'voltage': '400V', 'output_w': 37000, 'rated_torque_nm': 236, 'max_torque_nm': 707, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 764, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR45K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU45KB4', 'voltage': '400V', 'output_w': 45000, 'rated_torque_nm': 286, 'max_torque_nm': 859, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 1377, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR55K1M4': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU55KB4', 'voltage': '400V', 'output_w': 55000, 'rated_torque_nm': 350, 'max_torque_nm': 1050, 'rated_speed_rpm': 1500, 'max_speed_rpm': 2500, 'inertia_1e4': 1637, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR601': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B', 'voltage': '200V', 'output_w': 6000, 'rated_torque_nm': 57.3, 'max_torque_nm': 172, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 176, 'brake_inertia_1e4': 196, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR6014': {'series': 'HG-JR', 'amplifier': 'MR-J4-700B4', 'voltage': '400V', 'output_w': 6000, 'rated_torque_nm': 57.3, 'max_torque_nm': 172, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 176, 'brake_inertia_1e4': 196, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR801': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB', 'voltage': '200V', 'output_w': 8000, 'rated_torque_nm': 76.4, 'max_torque_nm': 229, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 220, 'brake_inertia_1e4': 240, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR8014': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB4', 'voltage': '400V', 'output_w': 8000, 'rated_torque_nm': 76.4, 'max_torque_nm': 229, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 220, 'brake_inertia_1e4': 240, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR12K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB', 'voltage': '200V', 'output_w': 12000, 'rated_torque_nm': 115, 'max_torque_nm': 345, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 315, 'brake_inertia_1e4': 336, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR12K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-11KB4', 'voltage': '400V', 'output_w': 12000, 'rated_torque_nm': 115, 'max_torque_nm': 345, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 315, 'brake_inertia_1e4': 336, 'inertia_ratio_limit': 10, 'power_kit': 'MR-PWCNS3', 'encoder': 'enecbl', 'brake_kit': 'MR-BKCN', 'brake_available': True},
    'HG-JR15K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-15KB', 'voltage': '200V', 'output_w': 15000, 'rated_torque_nm': 143, 'max_torque_nm': 429, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 489, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR15K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-15KB4', 'voltage': '400V', 'output_w': 15000, 'rated_torque_nm': 143, 'max_torque_nm': 429, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 489, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR20K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB', 'voltage': '200V', 'output_w': 20000, 'rated_torque_nm': 191, 'max_torque_nm': 573, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 627, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR20K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB4', 'voltage': '400V', 'output_w': 20000, 'rated_torque_nm': 191, 'max_torque_nm': 573, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 627, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR25K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB', 'voltage': '200V', 'output_w': 25000, 'rated_torque_nm': 239, 'max_torque_nm': 717, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 764, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR25K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-22KB4', 'voltage': '400V', 'output_w': 25000, 'rated_torque_nm': 239, 'max_torque_nm': 717, 'rated_speed_rpm': 1000, 'max_speed_rpm': 2000, 'inertia_1e4': 764, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR30K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU30KB', 'voltage': '200V', 'output_w': 30000, 'rated_torque_nm': 286, 'max_torque_nm': 858, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 1377, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR30K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU30KB4', 'voltage': '400V', 'output_w': 30000, 'rated_torque_nm': 286, 'max_torque_nm': 858, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 1377, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR37K1': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU37KB', 'voltage': '200V', 'output_w': 37000, 'rated_torque_nm': 353, 'max_torque_nm': 1059, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 1637, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
    'HG-JR37K14': {'series': 'HG-JR', 'amplifier': 'MR-J4-DU37KB4', 'voltage': '400V', 'output_w': 37000, 'rated_torque_nm': 353, 'max_torque_nm': 1059, 'rated_speed_rpm': 1000, 'max_speed_rpm': 1500, 'inertia_1e4': 1637, 'brake_inertia_1e4': None, 'inertia_ratio_limit': 10, 'power_kit': 'terminal-box', 'encoder': 'enecbl', 'brake_kit': None, 'brake_available': False},
}

# Encoder cables (ch.5): MR-J3ENSCBL p.5-19, MR-EKCBL p.5-13,
# MR-J3ENCBL direct p.5-12, MR-ENECBL_-H-MTH p.5-22.
J3ENS_LENGTHS = {"L": [2, 5, 10, 20, 30], "H": [2, 5, 10, 20, 30, 40, 50]}
EKCBL_LENGTHS = {"L": [20, 30], "H": [20, 30, 40, 50]}
EKCBL_4WIRE_LENGTHS = {30, 40, 50}  # 4-wire type, set [Pr. PC04] or AL.16
J3ENC_LENGTHS = [2, 5, 10]
ENECBL_LENGTHS = [2, 5, 10, 20, 30, 40, 50]
# Finished power / brake cables for HG-MR & HG-KR (p.5-28 / p.5-31)
PWS1_LENGTHS = [2, 5, 10]
BKS1_LENGTHS = [2, 5, 10]
ENCODER_MAX_M = 50

# Power connector kits for self-fabricated power cables (p.5-7, p.5-8)
POWER_KITS = {
    "MR-PWCNS4": "wire 2-3.5 mm2 (AWG14-12), cable OD 10.5-14.1 mm, IP67",
    "MR-PWCNS5": "wire 5.5-8 mm2 (AWG10-8), cable OD 12.5-16 mm, IP67",
    "MR-PWCNS3": "wire 14-22 mm2 (AWG6-4), cable OD 22-23.8 mm, IP67",
}
# Brake connector kits (p.5-8, p.5-9); straight plug, angle variants exist
BRAKE_KITS = {
    "MR-BKCNS1": "straight plug; angle variant MR-BKCNS1A, screw-lock "
                  "variants MR-BKCNS2 / MR-BKCNS2A, IP67",
    "MR-BKCN": "wire 0.3-1.25 mm2 (AWG22-16), cable OD 5-8.3 mm, IP65",
}
# Encoder connector kits for self-fabricated encoder cables (p.5-16,
# p.5-22, p.5-25) and absolute-position battery (p.5-25, diagrams
# p.5-2 / p.5-3). The battery in this manual is MR-BAT6V1BJ; the
# MR-BAT6V1SET set is not listed in this manual.
ENCODER_KITS = {
    "j3ens-kr": "MR-ECNM (for MR-EKCBL-type self-fabricated cable)",
    "j3ens": "MR-J3SCNS (one-touch) / MR-ENCNS2 (screw-lock); "
             "angle variants MR-J3SCNSA / MR-ENCNS2A",
    "enecbl": "MR-ENECNS",
}
# Cooling-fan power connector kit for large HG-JR with terminal box
# (printed p.5-10): wire 0.3-1.25 mm2, cable OD 8.3-11.3 mm, IP67.
PWCNF_NOTE = "wire 0.3-1.25 mm2 (AWG22-16), cable OD 8.3-11.3 mm, IP67"
BATTERY_NOTE = ("absolute-position battery MR-BAT6V1BJ on amplifier CN4; "
                "optional relay cable MR-BT6VCBL03M (0.3 m) keeps "
                "absolute data when the encoder cable is unplugged")

# SSCNET III/H optical fiber cables for MR-J4-B (MR-J4-B technical
# manual, section 11.1.3, printed p.11-8; also wiring note p.3-13).
# (length code in model, length m, suffix, kind)
SSCNET_FIBERS = [
    ("015", 0.15, "", "in-cabinet standard"),
    ("03", 0.3, "", "in-cabinet standard"),
    ("05", 0.5, "", "in-cabinet standard"),
    ("1", 1, "", "in-cabinet standard"),
    ("3", 3, "", "in-cabinet standard"),
    ("5", 5, "-A", "out-of-cabinet standard"),
    ("10", 10, "-A", "out-of-cabinet standard"),
    ("20", 20, "-A", "out-of-cabinet standard"),
    ("30", 30, "-B", "long-distance, high flex life"),
    ("40", 40, "-B", "long-distance, high flex life"),
    ("50", 50, "-B", "long-distance, high flex life"),
]
SSCNET_MAX_M = 50  # longest standard segment; longer: SC-J3BUS_-C
# (1-100 m in 1 m steps, Mitsubishi Electric System Service, appendix
# 10, printed p.附-43 of the MR-J4-B manual)


@dataclass
class Result:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)  # {role, model, note}
    notes: list[str] = field(default_factory=list)
    candidates: list[dict] = field(default_factory=list)  # select_motor
    fiber: dict | None = None  # SSCNET fiber segments, when requested

    def to_dict(self) -> dict:
        d = {
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "items": self.items,
            "notes": self.notes,
        }
        if self.candidates:
            d["candidates"] = self.candidates
        if self.fiber is not None:
            d["fiber"] = self.fiber
        return d


# Model-designation suffixes after the base model (manual printed
# p.6-1 HG-MR/KR, p.7-1 HG-SR, p.8-1 HG-JR): B = brake, J = oil seal,
# G1/G5/G7 (SR also G1H) = reducer, K = keyway shaft, D = D-cut shaft
# (HG-MR/KR 053/13 only; K is 23-73 there), W0C = functional-safety
# type. Anything else (e.g. HG-KR430, HG-JR9034XYZ) is not a model.
_SUFFIX_PATTERNS = {
    "HG-MR": re.compile(r"^(B?)(J?)(G1|G5|G7)?([KD]?)(W0C)?$"),
    "HG-KR": re.compile(r"^(B?)(J?)(G1|G5|G7)?([KD]?)(W0C)?$"),
    "HG-SR": re.compile(r"^(B?)(J?)(G1H|G1|G5|G7)?(K?)(W0C)?$"),
    "HG-JR": re.compile(r"^(B?)(K?)(W0C)?$"),
}


def _valid_motor_suffix(base: str, suffix: str) -> bool:
    m = MOTORS[base]
    hit = _SUFFIX_PATTERNS[m["series"]].match(suffix)
    if not hit:
        return False
    if hit.group(1) == "B" and not m["brake_available"]:
        return False  # no brake variant exists for this motor
    if m["series"] in ("HG-MR", "HG-KR"):
        shaft = hit.group(4)
        small = base.endswith(("053", "13"))
        if shaft == "K" and small:
            return False
        if shaft == "D" and not small:
            return False
    return True


def motor_base(motor: str) -> str | None:
    """HG-KR43BJK -> HG-KR43 ; HG-JR12K14B -> HG-JR12K14 (longest match).

    The suffix after the base must be a manual model-designation
    suffix; otherwise the model cannot be confirmed (None).
    """
    m = motor.strip().upper()
    for base in sorted(MOTORS, key=len, reverse=True):
        if m.startswith(base) and _valid_motor_suffix(base, m[len(base):]):
            return base
    return None


def _amplifier_base(amp: str) -> str:
    """MR-J4-40B-RJ010 -> MR-J4-40B (variant suffixes not checked)."""
    a = amp.strip().upper()
    return re.sub(r"-(RJ010|RJ020|RJ|GF)$", "", a)


def _acceptable_amplifiers(motor: dict) -> set[str]:
    """Amplifier variants that actually exist for this motor's manual
    combination (printed p.6-2, p.7-2/7-3, p.8-2..8-8).

    A/B types exist at every capacity/voltage in scope. GF exists
    except: drive units (MR-J4-DU.. are A/B only) and 400 V 70
    (there is no MR-J4-70GF4; GF4 starts at 60/100). 100 V A1/B1
    variants exist only for HG-MR/HG-KR 053/13/23/43 (capacities
    10/20/40) - not for 73, and there is no GF 100 V type.
    """
    rec = motor["amplifier"]              # e.g. MR-J4-70B, MR-J4-DU30KB4
    stem = re.sub(r"B4?$", "", rec)        # MR-J4-70, MR-J4-DU30K
    volt = "4" if rec.endswith("B4") else ""
    capacity = stem.rsplit("-", 1)[-1]     # 70, DU30K, 11K
    out = {stem + "A" + volt, stem + "B" + volt}
    if not capacity.startswith("DU") and not (capacity == "70" and volt):
        out.add(stem + "GF" + volt)
    if motor["series"] in ("HG-MR", "HG-KR") and capacity in ("10", "20", "40"):
        out |= {stem + "A1", stem + "B1"}
    return out


AMPLIFIER_TYPES = ("A", "B", "GF")  # A pulse/analogue, B SSCNET, GF


def amplifier_variant(motor, amplifier_type: str = "B") -> str | None:
    """Same-capacity amplifier model of the requested type for a motor
    (base model string or MOTORS dict), or None when that variant does
    not exist in the manual combination tables.

    Only models from _acceptable_amplifiers are ever returned, so a
    non-existent variant (e.g. MR-J4-DU30KGF, MR-J4-70GF4) can never
    be produced. A and B exist at every capacity/voltage in scope;
    GF does not exist for drive units or 400 V 70.
    """
    m = MOTORS[motor] if isinstance(motor, str) else motor
    t = str(amplifier_type).strip().upper()
    if t not in AMPLIFIER_TYPES:
        return None
    rec = m["amplifier"]                   # recommended, always B/B4
    stem = re.sub(r"B4?$", "", rec)
    volt = "4" if rec.endswith("B4") else ""
    candidate = stem + t + volt
    return candidate if candidate in _acceptable_amplifiers(m) else None


def _pick(lengths: list[int], distance: float) -> int | None:
    for length in lengths:
        if length >= distance:
            return length
    return None


def _fiber_for(distance_m: float) -> tuple[str, str] | None:
    """Smallest MR-J3BUS model covering distance_m, or None if > 50 m."""
    for code, length, suffix, kind in SSCNET_FIBERS:
        if length >= distance_m:
            return f"MR-J3BUS{code}M{suffix}", kind
    return None


def select_sscnet_fiber(
    controller_distance_m: float,
    axes: int = 1,
    amp_spacing_m: float = 0.5,
) -> Result:
    """Select SSCNET III/H fiber segments for an MR-J4-B daisy chain:
    controller -> amplifier 1 -> amplifier 2 -> ... (CN1A in, CN1B out).

    controller_distance_m: controller to first amplifier.
    axes: number of amplifiers in the chain.
    amp_spacing_m: distance between neighbouring amplifiers.
    Each segment gets the smallest manual length option that covers it;
    a segment over 50 m is an error (standard cables stop at 50 m).
    """
    r = Result(ok=True)
    if controller_distance_m is None or controller_distance_m <= 0:
        r.ok = False
        r.errors.append("controller_distance_m must be positive.")
        return r
    if axes is None or int(axes) < 1:
        r.ok = False
        r.errors.append("axes must be at least 1.")
        return r
    axes = int(axes)
    if amp_spacing_m is None or amp_spacing_m < 0 or (axes > 1 and amp_spacing_m <= 0):
        r.ok = False
        r.errors.append("amp_spacing_m must be positive when axes > 1.")
        return r

    segments = [("controller -> amplifier 1", controller_distance_m)]
    segments += [(f"amplifier {i} -> amplifier {i + 1}", amp_spacing_m)
                 for i in range(1, axes)]
    fiber_segments = []
    quantities: dict[str, int] = {}
    for label, dist in segments:
        picked = _fiber_for(dist)
        if picked is None:
            r.ok = False
            r.errors.append(
                f"SSCNET segment {label} is {dist:g} m, over the 50 m "
                "maximum for MR-J3BUS standard fiber cables. Move the "
                "controller/amplifier closer, split the chain, or use "
                "the SC-J3BUS_-C long-distance fiber (1-100 m, "
                "Mitsubishi Electric System Service; MR-J4-B manual "
                "appendix 10)."
            )
            fiber_segments.append({"segment": label, "distance_m": dist,
                                   "model": None})
            continue
        model, kind = picked
        quantities[model] = quantities.get(model, 0) + 1
        fiber_segments.append({"segment": label, "distance_m": dist,
                               "model": model, "kind": kind})
    r.fiber = {"axes": axes, "segments": fiber_segments,
               "quantities": quantities}
    for model, qty in quantities.items():
        kind = next(k for c, _l, s, k in SSCNET_FIBERS
                    if f"MR-J3BUS{c}M{s}" == model)
        r.items.append({
            "role": "SSCNET fiber",
            "model": model,
            "note": f"{kind}, x{qty} "
                    f"({' + '.join(s['segment'] for s in fiber_segments if s['model'] == model)})",
            "quantity": qty,
        })
    r.notes.append(
        "SSCNET III/H daisy chain: controller into CN1A, CN1B out to the "
        "next amplifier; cap the unused CN1B on the last amplifier. "
        "Minimum bend radius 25 mm (30 mm for the -B cable part); do "
        "not kink, crush or pull the fiber (MR-J4-B manual 2.4, 11.1.3)."
    )
    return r


def _merge_fiber(r: Result, sscnet_distance_m, axes, amp_spacing_m) -> None:
    if sscnet_distance_m is None:
        return
    fiber = select_sscnet_fiber(sscnet_distance_m, axes=axes or 1,
                                amp_spacing_m=amp_spacing_m)
    r.fiber = fiber.fiber
    r.items.extend(fiber.items)
    r.notes.extend(fiber.notes)
    r.warnings.extend(fiber.warnings)
    if not fiber.ok:
        r.ok = False
        r.errors.extend(fiber.errors)


def check_selection(
    motor: str,
    amplifier: str | None = None,
    distance_m: float = 5,
    brake: bool = False,
    lead: str = "A1",          # A1 load-side, A2 opposite-load-side (KR/MR)
    flex: str = "H",           # H high-flex-life, L standard
    encoder_route: str = "j3ens",  # "j3ens", "ekcbl" or "direct" (KR/MR)
    sscnet_distance_m: float | None = None,  # controller -> amplifier 1
    axes: int | None = None,                 # amplifiers in the chain
    amp_spacing_m: float = 0.5,              # between amplifiers
    amplifier_type: str | None = None,       # "A" pulse, "B" SSCNET, "GF"
) -> Result:
    r = Result(ok=True)
    base = motor_base(motor)
    lead = lead.upper()
    flex = flex.upper()

    if base is None:
        r.ok = False
        r.errors.append(
            f"Motor {motor!r} is not in the database (HG-MR / HG-KR / "
            "HG-SR / HG-JR from the HG manual), so its cables cannot be "
            "confirmed. No selection was generated rather than guessing."
        )
        return r
    m = MOTORS[base]
    series = m["series"]
    if lead not in ("A1", "A2"):
        r.ok = False
        r.errors.append("lead must be A1 (load-side) or A2 (opposite-load-side).")
        return r
    if flex not in ("H", "L"):
        r.ok = False
        r.errors.append("flex must be H (high flex life) or L (standard).")
        return r
    if distance_m <= 0:
        r.ok = False
        r.errors.append("distance_m must be positive.")
        return r
    if brake and not m["brake_available"]:
        r.ok = False
        r.errors.append(
            f"{base} has no electromagnetic-brake variant in the manual "
            "(HG-JR 1500 r/min from 22 kW and 1000 r/min from 15 kW). "
            "Choose a smaller frame or an external brake."
        )
        return r

    amp_type = (amplifier_type or "B").strip().upper()
    if amp_type not in AMPLIFIER_TYPES:
        r.ok = False
        r.errors.append('amplifier_type must be "A" (pulse/analogue), '
                        '"B" (SSCNET fibre) or "GF".')
        return r
    chosen_amp = amplifier_variant(m, amp_type)
    if chosen_amp is None:
        r.ok = False
        valid = "/".join(sorted(_acceptable_amplifiers(m)))
        r.errors.append(
            f"No {amp_type}-type amplifier exists for {base} in the "
            f"manual combination (valid variants: {valid}). "
            "GF has no drive-unit (DU) or 400 V 70 variant."
        )
        return r
    if amp_type != "B" and sscnet_distance_m is not None:
        r.ok = False
        r.errors.append(
            f"SSCNET fibre is for B-type amplifiers only; the chosen "
            f"{amp_type}-type amplifier {chosen_amp} does not use it. "
            "Drop sscnet_distance_m or choose amplifier_type B."
        )
        return r
    r.notes.append(
        f"{base}: {m['output_w']} W, rated {m['rated_torque_nm']:g} N·m "
        f"at {m['rated_speed_rpm']} r/min, {m['voltage']} class, "
        f"recommended amplifier {chosen_amp} ({amp_type} type)."
    )
    r.items.append({
        "role": "amplifier",
        "model": chosen_amp,
        "note": {"A": "MR-J4 A type, pulse/analogue command; "
                      "no SSCNET fibre",
                 "B": "MR-J4 B type, SSCNET III/H fibre network; "
                      "needs a Mitsubishi motion controller",
                 "GF": "MR-J4 GF type"}[amp_type],
    })
    if amplifier:
        given = _amplifier_base(amplifier)
        if given in _acceptable_amplifiers(m):
            r.notes.append(f"Amplifier {amplifier} matches the manual combination.")
            if amplifier_type is not None and given != chosen_amp:
                r.warnings.append(
                    f"Explicit amplifier {given} overrides "
                    f"amplifier_type={amp_type} ({chosen_amp}); the "
                    "explicit model is the one validated."
                )
                r.items[0]["model"] = given
            if amplifier.strip().upper() != given:
                r.warnings.append(
                    "Amplifier variant suffix (-RJ/-GF/...) was not checked; "
                    "confirm the variant against the manual."
                )
            if given.endswith(("A1", "B1")):
                r.notes.append("100 V class amplifier variant.")
        else:
            r.ok = False
            extra = ""
            if series == "HG-JR" and m["rated_speed_rpm"] == 3000:
                extra = (" (A one-size-larger amplifier is listed for "
                         "400% max torque; see combination table.)")
            valid = "/".join(sorted(_acceptable_amplifiers(m)))
            r.errors.append(
                f"Amplifier {amplifier} does not exist as a combination "
                f"with {base}; manual combination is {m['amplifier']} "
                f"(valid variants: {valid}).{extra}"
            )

    # Encoder cable
    if distance_m > ENCODER_MAX_M:
        r.ok = False
        r.errors.append(
            f"Distance {distance_m:g} m exceeds the {ENCODER_MAX_M} m encoder-cable limit. "
            "No such finished encoder cable exists in the manual (e.g. a 55M/65M/70M "
            "model would be fictitious). Move the amplifier closer, or put the amplifier "
            "in a remote cabinet and run SSCNET fibre (single segment also max 50 m, "
            "daisy-chain for longer runs)."
        )
        return r

    if encoder_route == "ekcbl":
        if series not in ("HG-MR", "HG-KR"):
            r.ok = False
            r.errors.append("MR-EKCBL route is for HG-MR/HG-KR only.")
            return r
        length = _pick(EKCBL_LENGTHS[flex], distance_m)
        if length is None:
            r.ok = False
            r.errors.append(
                f"No MR-EKCBL-{flex} length covers {distance_m:g} m "
                f"(available: {EKCBL_LENGTHS[flex]}). Use the MR-J3ENSCBL route."
            )
            return r
        r.items.append({"role": "encoder cable (amplifier side)",
                        "model": f"MR-EKCBL{length}M-{flex}", "note": "IP20"})
        r.items.append({"role": "encoder cable (motor side, 0.3 m)",
                        "model": f"MR-J3JCBL03M-{lead}-L",
                        "note": "required with MR-EKCBL"})
        if length in EKCBL_4WIRE_LENGTHS:
            r.warnings.append(
                "This length is 4-wire type: set the amplifier parameter for 4-wire "
                "encoder ([Pr. PC04] on MR-J4-B) or it will alarm AL.16."
            )
    elif encoder_route == "direct":
        if series not in ("HG-MR", "HG-KR"):
            r.ok = False
            r.errors.append("MR-J3ENCBL direct route is for HG-MR/HG-KR only.")
            return r
        length = _pick(J3ENC_LENGTHS, distance_m)
        if length is None:
            r.ok = False
            r.errors.append(
                f"MR-J3ENCBL direct encoder cable only goes to 10 m "
                f"(2/5/10 m); {distance_m:g} m needs the MR-J3ENSCBL or "
                "MR-EKCBL relay route."
            )
            return r
        r.items.append({"role": "encoder cable",
                        "model": f"MR-J3ENCBL{length}M-{lead}-{flex}",
                        "note": "IP65, direct connection, no motor-side short cable"})
    elif encoder_route == "j3ens":
        if m["encoder"] == "enecbl":
            length = _pick(ENECBL_LENGTHS, distance_m)
            r.items.append({"role": "encoder cable",
                            "model": f"MR-ENECBL{length}M-H-MTH",
                            "note": "IP67, high-flex; this motor does not use "
                                    "MR-J3ENSCBL"})
        else:
            length = _pick(J3ENS_LENGTHS[flex], distance_m)
            if length is None:
                r.ok = False
                r.errors.append(
                    f"No MR-J3ENSCBL-{flex} length covers {distance_m:g} m "
                    f"(available: {J3ENS_LENGTHS[flex]}). "
                    + ("The -L type stops at 30 m; use -H for 40/50 m."
                       if flex == "L" else "")
                )
                return r
            r.items.append({"role": "encoder cable",
                            "model": f"MR-J3ENSCBL{length}M-{flex}",
                            "note": "IP67"})
            if series in ("HG-MR", "HG-KR"):
                r.items.append({"role": "encoder cable (motor side, 0.3 m)",
                                "model": f"MR-J3JSCBL03M-{lead}-L",
                                "note": "required for HG-MR/HG-KR with MR-J3ENSCBL"})
    else:
        r.ok = False
        r.errors.append("encoder_route must be 'j3ens', 'ekcbl' or 'direct'.")
        return r

    # Power and brake
    if series in ("HG-MR", "HG-KR"):
        length = _pick(PWS1_LENGTHS, distance_m)
        if length is not None:
            r.items.append({"role": "motor power cable",
                            "model": f"MR-PWS1CBL{length}M-{lead}-{flex}",
                            "note": "IP65"})
            if brake:
                r.items.append({"role": "brake cable",
                                "model": f"MR-BKS1CBL{length}M-{lead}-{flex}",
                                "note": "IP65, brake supply DC 24 V"})
        else:
            r.warnings.append(
                f"Finished power/brake cables for {series} only go up to 10 m "
                f"(2/5/10 m). At {distance_m:g} m they must be self-fabricated; "
                "do not order a longer MR-PWS1CBL/MR-BKS1CBL model - it does "
                "not exist. Also check voltage drop on long runs. "
                "0.3 m relay stubs MR-PWS2CBL03M / MR-BKS2CBL03M exist for "
                "the relay-type wiring in the manual."
            )
            r.items.append({"role": "motor power cable",
                            "model": "self-fabricated (relay stub "
                                     f"MR-PWS2CBL03M-{lead}-L + own cable)",
                            "note": "no finished model over 10 m"})
            if brake:
                r.items.append({"role": "brake cable",
                                "model": "self-fabricated (relay stub "
                                         f"MR-BKS2CBL03M-{lead}-L + own cable)",
                                "note": "no finished model over 10 m"})
    else:
        kit = m["power_kit"]
        if kit == "terminal-box":
            r.items.append({"role": "motor power cable",
                            "model": "self-fabricated to motor terminal box",
                            "note": "no power connector kit is listed for this "
                                    "motor in the manual; size the cable for "
                                    "the rated current and check voltage drop"})
            r.items.append({"role": "cooling-fan power connector kit",
                            "model": "MR-PWCNF",
                            "note": PWCNF_NOTE})
        else:
            r.items.append({"role": "motor power cable",
                            "model": f"self-fabricated + {kit} connector kit",
                            "note": POWER_KITS[kit]})
        if brake:
            bkit = m["brake_kit"]
            r.items.append({"role": "brake cable",
                            "model": f"self-fabricated + {bkit} connector kit",
                            "note": BRAKE_KITS[bkit] + "; brake supply DC 24 V"})

    # Corresponding accessories (verified in ch.5)
    kit_key = ("j3ens-kr" if series in ("HG-MR", "HG-KR")
               else m["encoder"])
    r.items.append({"role": "accessory: encoder connector kit "
                            "(only if self-fabricating the encoder cable)",
                    "model": ENCODER_KITS[kit_key].split(" (")[0],
                    "note": ENCODER_KITS[kit_key]})
    r.notes.append("Accessory: " + BATTERY_NOTE + ".")
    _merge_fiber(r, sscnet_distance_m, axes, amp_spacing_m)
    return r


# --- Motor / amplifier selection （选型） -----------------------------------

def select_motor(
    load_torque_nm: float | None = None,
    required_speed_rpm: float | None = None,
    load_inertia_kgm2: float | None = None,
    voltage_class: str | None = None,   # "200V" or "400V"
    series: str | None = None,          # e.g. "HG-KR"
    brake: bool = False,
    distance_m: float | None = None,
    torque_margin: float = 1.0,
    power_kw: float | None = None,
    max_candidates: int = 5,
    sscnet_distance_m: float | None = None,  # controller -> amplifier 1
    axes: int | None = None,                 # amplifiers in the chain
    amp_spacing_m: float = 0.5,              # between amplifiers
    amplifier_type: str = "B",               # "A" pulse, "B" SSCNET, "GF"
) -> Result:
    """Rank motors whose rated torque (x margin) covers the load torque
    and whose rated speed covers the required speed, smallest first.

    Give either load_torque_nm, or power_kw + required_speed_rpm
    (torque [N·m] = 9550 x power [kW] / speed [r/min]).
    Each candidate includes the amplifier (amplifier_type "A" pulse/
    analogue, "B" SSCNET fibre, "GF"; same capacity, only variants
    that exist in the manual) and, when distance_m is given, the
    full corresponding cable set from check_selection. SSCNET fibre
    selection requires type B.
    """
    r = Result(ok=True)
    if load_torque_nm is None and power_kw is not None \
            and required_speed_rpm:
        load_torque_nm = 9550.0 * power_kw / required_speed_rpm
        r.notes.append(
            f"Load torque from power: 9550 x {power_kw:g} kW / "
            f"{required_speed_rpm:g} r/min = {load_torque_nm:.2f} N·m."
        )
    if load_torque_nm is None or load_torque_nm <= 0:
        r.ok = False
        r.errors.append("Give a positive load_torque_nm, or power_kw "
                        "together with required_speed_rpm.")
        return r
    if required_speed_rpm is None or required_speed_rpm <= 0:
        r.ok = False
        r.errors.append("required_speed_rpm must be positive.")
        return r
    if torque_margin <= 0:
        r.ok = False
        r.errors.append("torque_margin must be positive.")
        return r
    if voltage_class is not None:
        voltage_class = voltage_class.strip().upper().replace(" ", "")
        if voltage_class not in ("200V", "400V"):
            r.ok = False
            r.errors.append('voltage_class must be "200V" or "400V".')
            return r
    if series is not None:
        series = series.strip().upper()
        if series not in ("HG-MR", "HG-KR", "HG-SR", "HG-JR"):
            r.ok = False
            r.errors.append("series must be HG-MR, HG-KR, HG-SR or HG-JR.")
            return r
    amp_type = str(amplifier_type or "B").strip().upper()
    if amp_type not in AMPLIFIER_TYPES:
        r.ok = False
        r.errors.append('amplifier_type must be "A" (pulse/analogue), '
                        '"B" (SSCNET fibre) or "GF".')
        return r
    if amp_type != "B" and sscnet_distance_m is not None:
        r.ok = False
        r.errors.append(
            f"SSCNET fibre is for B-type amplifiers only; "
            f"{amp_type}-type amplifiers do not use it. Drop "
            "sscnet_distance_m or choose amplifier_type B."
        )
        return r

    need_torque = load_torque_nm * torque_margin
    pool = [(b, m) for b, m in MOTORS.items()
            if (voltage_class is None or m["voltage"] == voltage_class)
            and (series is None or m["series"] == series)
            and (not brake or m["brake_available"])]
    torque_ok = [(b, m) for b, m in pool if m["rated_torque_nm"] >= need_torque]
    both = [(b, m) for b, m in torque_ok
            if m["rated_speed_rpm"] >= required_speed_rpm]
    if not both:
        r.ok = False
        if not pool:
            r.errors.append("No motor matches the voltage/series/brake filters.")
        elif not torque_ok:
            biggest = max(pool, key=lambda x: x[1]["rated_torque_nm"])
            r.errors.append(
                f"No candidate: load torque x margin = {need_torque:.2f} N·m "
                f"exceeds the largest rated torque in scope "
                f"({biggest[0]}: {biggest[1]['rated_torque_nm']:g} N·m). "
                "Use a gearbox, parallel axes, or a series outside this tool."
            )
        else:
            fastest = max(torque_ok, key=lambda x: x[1]["rated_speed_rpm"])
            r.errors.append(
                f"No candidate: motors with enough torque top out at "
                f"{fastest[1]['rated_speed_rpm']} r/min rated "
                f"({fastest[0]}), below the required "
                f"{required_speed_rpm:g} r/min. Rated speed is the "
                "continuous limit; max speed is short-time only."
            )
        return r

    both.sort(key=lambda x: (x[1]["output_w"], x[1]["rated_torque_nm"], x[0]))
    for base, m in both[:max_candidates]:
        rotor = (m["brake_inertia_1e4"] if brake and m["brake_inertia_1e4"]
                 else m["inertia_1e4"]) * 1e-4
        cand_amp = amplifier_variant(m, amp_type)
        cand = {
            "motor": base + ("B" if brake else ""),
            "series": m["series"],
            "amplifier": cand_amp or m["amplifier"],
            "amplifier_type": amp_type if cand_amp else "B",
            "voltage_class": m["voltage"],
            "rated_output_w": m["output_w"],
            "rated_torque_nm": m["rated_torque_nm"],
            "max_torque_nm": m["max_torque_nm"],
            "rated_speed_rpm": m["rated_speed_rpm"],
            "max_speed_rpm": m["max_speed_rpm"],
            "torque_utilization_pct": round(
                100.0 * load_torque_nm / m["rated_torque_nm"], 1),
            "rotor_inertia_kgm2": rotor,
            "inertia_ratio_limit": m["inertia_ratio_limit"],
            "warnings": [],
        }
        if cand_amp is None:
            cand["warnings"].append(
                f"No {amp_type}-type amplifier exists for {base} in "
                f"the manual combination; B type {m['amplifier']} "
                "is shown instead. GF has no drive-unit (DU) or "
                "400 V 70 variant."
            )
        if load_inertia_kgm2 is not None:
            ratio = load_inertia_kgm2 / rotor
            cand["inertia_ratio"] = round(ratio, 2)
            if ratio > m["inertia_ratio_limit"]:
                cand["warnings"].append(
                    f"Load inertia ratio {ratio:.1f}x exceeds the manual's "
                    f"recommended {m['inertia_ratio_limit']}x for {base}; "
                    "expect tuning difficulty - consult the manual/vendor."
                )
        if distance_m is not None:
            cables = check_selection(base, cand["amplifier"],
                                     distance_m=distance_m, brake=brake,
                                     sscnet_distance_m=sscnet_distance_m,
                                     axes=axes,
                                     amp_spacing_m=amp_spacing_m,
                                     amplifier_type=cand["amplifier_type"])
            cand["cables"] = cables.to_dict()
            if not cables.ok:
                cand["warnings"].append(
                    "Cable set has errors at this distance; see cables.errors."
                )
        r.candidates.append(cand)
    if distance_m is None:
        _merge_fiber(r, sscnet_distance_m, axes, amp_spacing_m)
    r.notes.append(
        f"{len(both)} motor(s) meet torque x margin and rated speed; "
        f"showing {len(r.candidates)} smallest. Check peak torque, "
        "duty cycle and regenerative energy for the real motion profile "
        "before ordering."
    )
    return r


# --- Single part-number validation (BOM line check) ----------------------

_PATTERNS = [
    ("MR-J3ENSCBL", re.compile(r"^MR-J3ENSCBL(\d+)M-([LH])$"), J3ENS_LENGTHS),
    ("MR-EKCBL", re.compile(r"^MR-EKCBL(\d+)M-([LH])$"), EKCBL_LENGTHS),
    ("MR-J3ENCBL", re.compile(r"^MR-J3ENCBL(\d+)M-A[12]-([LH])$"),
     {"L": J3ENC_LENGTHS, "H": J3ENC_LENGTHS}),
    ("MR-ENECBL", re.compile(r"^MR-ENECBL(\d+)M-H-MTH$"),
     {"H": ENECBL_LENGTHS}),
    ("MR-PWS1CBL", re.compile(r"^MR-PWS1CBL(\d+)M-A[12]-([LH])$"),
     {"L": PWS1_LENGTHS, "H": PWS1_LENGTHS}),
    ("MR-BKS1CBL", re.compile(r"^MR-BKS1CBL(\d+)M-A[12]-([LH])$"),
     {"L": BKS1_LENGTHS, "H": BKS1_LENGTHS}),
]

_EXACT_KNOWN = {
    "MR-J3JSCBL03M-A1-L": "motor-side encoder short cable 0.3 m, load-side (HG-MR/HG-KR, with MR-J3ENSCBL)",
    "MR-J3JSCBL03M-A2-L": "motor-side encoder short cable 0.3 m, opposite-load-side (HG-MR/HG-KR, with MR-J3ENSCBL)",
    "MR-J3JCBL03M-A1-L": "motor-side encoder short cable 0.3 m, load-side (HG-MR/HG-KR, with MR-EKCBL)",
    "MR-J3JCBL03M-A2-L": "motor-side encoder short cable 0.3 m, opposite-load-side (HG-MR/HG-KR, with MR-EKCBL)",
    "MR-PWS2CBL03M-A1-L": "power relay stub 0.3 m, load-side (HG-MR/HG-KR)",
    "MR-PWS2CBL03M-A2-L": "power relay stub 0.3 m, opposite-load-side (HG-MR/HG-KR)",
    "MR-BKS2CBL03M-A1-L": "brake relay stub 0.3 m, load-side (HG-MR/HG-KR)",
    "MR-BKS2CBL03M-A2-L": "brake relay stub 0.3 m, opposite-load-side (HG-MR/HG-KR)",
    "MR-PWCNS4": "power connector kit (HG-SR51/81, HG-SR52(4)/102(4)/152(4), HG-JR53(4)-203(4), HG-JR3534/5034), wire 2-3.5 mm2",
    "MR-PWCNS5": "power connector kit (HG-SR121/201/301, HG-SR202(4)/352(4)/502(4), HG-JR353/503), wire 5.5-8 mm2",
    "MR-PWCNS3": "power connector kit (HG-SR421, HG-SR702(4), HG-JR703(4)/903(4), HG-JR701M(4)-15K1M(4), HG-JR601(4)-12K1(4)), wire 14-22 mm2",
    "MR-BKCNS1": "brake connector kit, straight plug (HG-SR, HG-JR53(4)-903(4))",
    "MR-BKCNS1A": "brake connector kit, angle plug (HG-SR, HG-JR53(4)-903(4))",
    "MR-BKCNS2": "brake connector kit, straight screw-lock plug (HG-SR, HG-JR53(4)-903(4))",
    "MR-BKCNS2A": "brake connector kit, angle screw-lock plug (HG-SR, HG-JR53(4)-903(4))",
    "MR-BKCN": "brake connector kit (HG-JR701M(4)-15K1M(4), HG-JR601(4)-12K1(4)), wire 0.3-1.25 mm2",
    "MR-PWCNF": "cooling-fan power connector kit (large HG-JR with terminal box), " + PWCNF_NOTE,
    "MR-ECNM": "encoder connector kit for self-fabricated MR-EKCBL-type cables (HG-MR/HG-KR)",
    "MR-J3SCNS": "encoder connector kit, one-touch (HG-SR, HG-JR53(4)-903(4); also listed for HG-MR/HG-KR)",
    "MR-J3SCNSA": "encoder connector kit, one-touch angle (HG-SR, HG-JR53(4)-903(4))",
    "MR-ENCNS2": "encoder connector kit, screw-lock (HG-SR, HG-JR53(4)-903(4))",
    "MR-ENCNS2A": "encoder connector kit, screw-lock angle (HG-SR, HG-JR53(4)-903(4))",
    "MR-ENECNS": "encoder connector kit for self-fabricated MR-ENECBL cables (large HG-JR)",
    "MR-BAT6V1BJ": "absolute-position battery for amplifier CN4",
    "MR-BT6VCBL03M": "battery relay cable 0.3 m, for MR-BAT6V1BJ",
}


def check_cable_model(model: str) -> Result:
    """Validate one cable part number, e.g. from a BOM or a generated list."""
    r = Result(ok=True)
    m = model.strip().upper()

    if m.startswith("HG-"):
        base = motor_base(m)
        if base is not None:
            mm = MOTORS[base]
            r.items.append({
                "role": "servo motor",
                "model": m,
                "note": f"{mm['series']} {mm['output_w']} W, "
                        f"{mm['voltage']} class, recommended amplifier "
                        f"{mm['amplifier']}",
            })
        elif any(m.startswith(b) for b in MOTORS):
            r.ok = False
            r.errors.append(
                f"{m} does not exist: the suffix after the base model "
                "is not a manual model-designation suffix (B brake, "
                "J oil seal, G1/G5/G7 reducer, K/D shaft, W0C "
                "functional-safety; printed p.6-1/7-1/8-1)."
            )
        else:
            r.ok = False
            r.errors.append(
                f"{m} is not in the database (HG-MR/HG-KR/HG-SR/HG-JR), "
                "so its existence cannot be confirmed."
            )
        return r

    if m in _EXACT_KNOWN:
        r.items.append({"role": "cable/kit", "model": m, "note": _EXACT_KNOWN[m]})
        return r

    fiber = re.match(r"^MR-J3BUS(\d+)M(-[AB])?$", m)
    if fiber:
        code, suffix = fiber.group(1), fiber.group(2) or ""
        valid = {c: (length, s, kind)
                 for c, length, s, kind in SSCNET_FIBERS}
        if code in valid and valid[code][1] == suffix:
            length, _s, kind = valid[code]
            r.items.append({
                "role": "SSCNET fiber",
                "model": m,
                "note": f"SSCNET III/H optical fiber, {length:g} m, {kind} "
                        "(MR-J4-B manual 11.1.3)",
            })
        else:
            r.ok = False
            r.errors.append(
                f"{m} does not exist: MR-J3BUS is only made as "
                "MR-J3BUS015M/03M/05M/1M/3M (in-cabinet), "
                "MR-J3BUS5M-A/10M-A/20M-A (out-of-cabinet) and "
                "MR-J3BUS30M-B/40M-B/50M-B (long-distance). "
                "Longest standard segment is 50 m."
            )
        return r

    sc_fiber = re.match(r"^SC-J3BUS(\d+)M-C$", m)
    if sc_fiber:
        length = int(sc_fiber.group(1))
        if 1 <= length <= 100:
            r.items.append({
                "role": "SSCNET fiber",
                "model": m,
                "note": f"SSCNET III/H long-distance fiber, {length} m, "
                        "ultra-high flex life (Mitsubishi Electric System "
                        "Service; MR-J4-B manual appendix 10)",
            })
        else:
            r.ok = False
            r.errors.append(
                f"{m} does not exist: SC-J3BUS_-C is made in 1-100 m "
                "in 1 m steps."
            )
        return r

    for family, pattern, lengths_by_flex in _PATTERNS:
        match = pattern.match(m)
        if match:
            length = int(match.group(1))
            flex = match.group(2) if match.lastindex and match.lastindex >= 2 else "H"
            valid = lengths_by_flex[flex]
            if length in valid:
                r.items.append({
                    "role": "cable",
                    "model": m,
                    "note": f"{family} {length} m, {'high-flex' if flex == 'H' else 'standard'} type",
                })
                if family == "MR-EKCBL" and length in EKCBL_4WIRE_LENGTHS:
                    r.warnings.append(
                        "4-wire type: set the amplifier 4-wire encoder parameter "
                        "([Pr. PC04] on MR-J4-B) or it will alarm AL.16."
                    )
            else:
                r.ok = False
                r.errors.append(
                    f"{m} does not exist: {family}-{flex} is only made in "
                    f"{'/'.join(str(x) for x in valid)} m."
                )
            return r

    r.ok = False
    r.errors.append(
        f"{m} is not in the database, so its existence cannot be confirmed. "
        "Treat it as unverified (a common failure mode is an invented model) "
        "and check it against the manual before ordering."
    )
    return r
