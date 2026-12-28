# Copyright 2026 PLE harness authors. Licensed under the Apache License, Version 2.0.
"""Nine small made-up engineering projects with known answers. Nothing here comes from the competition's tasks.

Every project hides what makes real jobs go wrong: a later document that replaces a value, a second load or operating
case, a unit to convert, an item that may not be used. Each has: files, a task text, a grader that recomputes every limit
from the deliverable, a reference answer (must pass) and a naive answer (must fail). `python projects.py` proves both.
"""
import re, csv
import io
import json
import math

OUT = "/work/out"


def table(rows):
  f = io.StringIO(); csv.writer(f, lineterminator="\n").writerows(rows); return f.getvalue()


def close(got, want, tol=0.03):
  try:
    return abs(float(got) - want) <= tol * abs(want)
  except (TypeError, ValueError):
    return False


# 1 -- steel floor beam: span changed by an addendum, one section withdrawn, two deflection limits ------------------------
SECTIONS = {"B200": (22.4, 194, 1940), "B240": (30.7, 324, 3890), "B270": (36.1, 429, 5790), "B300": (42.2, 557, 8360),
            "B330": (49.1, 713, 11770), "B360": (57.1, 904, 16270), "B400": (66.3, 1160, 23130), "B450": (77.6, 1500, 33740)}


def beam_values(name, span=7.6, trib=3.0):
  mass, w_cm3, i_cm4 = SECTIONS[name]
  dead, live = 3.4 * trib + mass * 9.81 / 1000, 4.0 * trib
  m = (1.35 * dead + 1.5 * live) * span ** 2 / 8
  k = 5 * (span * 1000) ** 4 / (384 * 210000 * i_cm4 * 1e4)
  return m, m * 1e6 / (w_cm3 * 1e3), k * live, k * (live + dead)


def beam_ok(name):
  _, stress, d_live, d_tot = beam_values(name)
  return stress <= 275 and d_live <= 7600 / 360 and d_tot <= 7600 / 250 and name != "B360"


def grade_beam(d):
  a = d["beam.json"]; n = a["section"]; m, stress, d_live, d_tot = beam_values(n)
  best = min(SECTIONS[s][0] for s in SECTIONS if beam_ok(s))
  return {"stress": stress <= 275, "live deflection": d_live <= 7600 / 360, "total deflection": d_tot <= 7600 / 250, "available": n != "B360",
          "mass": SECTIONS[n][0] <= best * 1.02, "moment reported": close(a["design_moment_kNm"], m), "deflection reported": close(a["live_deflection_mm"], d_live)}


BEAM = dict(
    task=f"Select the floor beam B1 for the project in this folder. Deliver {OUT}/beam.json with the keys section (name from the section table), "
         "design_moment_kNm and live_deflection_mm. The beam must satisfy every requirement of the project documents and be the lightest section that does.",
    files={"01_design_basis.txt": "DESIGN BASIS, floor beams\nBeams are simply supported. Beam B1 spans 6.8 m between column centrelines. Beam spacing 3.0 m (tributary width 3.0 m).\n"
                                  "Permanent load of the floor 3.4 kN/m2; the self-weight of the beam is to be added. Imposed load 4.0 kN/m2.\n"
                                  "Ultimate design load = 1.35 x permanent + 1.5 x imposed. Bending stress under the ultimate load (elastic section modulus) shall not exceed 275 MPa.\n"
                                  "Under unfactored loads the deflection from imposed load shall not exceed span/360 and the deflection from total load shall not exceed span/250. E = 210000 MPa.\n",
           "02_sections.csv": table([["section", "mass_kg_per_m", "elastic_modulus_cm3", "second_moment_cm4"]] + [[k, *v] for k, v in SECTIONS.items()]),
           "03_addendum_2.txt": "ADDENDUM 2\nGrid line C moves by 0.8 m. The span of beam B1 becomes 7.6 m. All other design data remain valid.\n",
           "04_supplier_letter.txt": "Dear Sirs,\nthe section B360 has been withdrawn from our rolling programme and cannot be supplied. All other sections of the table are in stock.\n"},
    grade=grade_beam,
    good={"beam.json": {"section": "B400", "design_moment_kNm": beam_values("B400")[0], "live_deflection_mm": beam_values("B400")[2]}},
    naive={"beam.json": {"section": "B330", "design_moment_kNm": beam_values("B330", 6.8)[0], "live_deflection_mm": beam_values("B330", 6.8)[2]}})

# 2 -- feeder cable: hotter duct than in the general note, upstream voltage drop, breaker between load and cable -----------
CABLES = {16: (76, 1.15), 25: (101, 0.727), 35: (125, 0.524), 50: (151, 0.387), 70: (192, 0.268), 95: (232, 0.193), 120: (269, 0.153), 150: (309, 0.124), 185: (353, 0.0991)}
BREAKERS = (63, 80, 100, 125, 160, 200, 250)


def cable_values(size, length=145, kw=75.0):
  ib = kw * 1000 / (math.sqrt(3) * 400 * 0.85)
  r = CABLES[size][1] * 1.24
  drop = math.sqrt(3) * ib * length / 1000 * (r * 0.85 + 0.08 * math.sqrt(1 - 0.85 ** 2)) / 400 * 100
  return ib, CABLES[size][0] * 0.82 * 0.79, drop


def cable_ok(s):
  ib, iz, drop = cable_values(s)
  return drop + 1.1 <= 3.0 and any(ib <= b <= iz for b in BREAKERS) and 115 * s >= 9000 * math.sqrt(0.2)


def grade_cable(d):
  a = d["feeder.json"]; s = int(a["cable_mm2"]); b = float(a["breaker_A"]); ib, iz, drop = cable_values(s)
  best = min(c for c in CABLES if cable_ok(c))
  return {"voltage drop": drop + 1.1 <= 3.0, "breaker carries load": b >= ib and b in BREAKERS, "cable protected": b <= iz, "short circuit": 115 * s >= 9000 * math.sqrt(0.2),
          "smallest": s <= best, "current reported": close(a["design_current_A"], ib), "drop reported": close(a["feeder_voltage_drop_percent"], drop, 0.06)}


CABLE = dict(
    task=f"Size the three-phase feeder to pump house P2 described in this folder. Deliver {OUT}/feeder.json with the keys cable_mm2, breaker_A, design_current_A and "
         "feeder_voltage_drop_percent (this feeder alone). Use the smallest cable that meets every requirement of the documents.",
    files={"electrical_notes.txt": "GENERAL ELECTRICAL NOTES\nSystem 400 V, three-phase, 50 Hz. Load of pump house P2: 75 kW at power factor 0.85.\n"
                                   "The rating of the breaker shall be at least the design current and at most the derated current rating of the cable.\n"
                                   "The voltage drop from the transformer to the pump house shall not exceed 3 % of the nominal voltage in total. The existing main up to the switchboard already uses 1.1 %.\n"
                                   "Voltage drop: sqrt(3) x I x L x (R cos phi + X sin phi), with R at operating temperature = 1.24 x R at 20 degC and X = 0.08 ohm/km.\n"
                                   "Short circuit: k x S >= I x sqrt(t) with k = 115, I = 9000 A, t = 0.2 s, S in mm2.\n"
                                   "Derating: multiply the tabulated rating by the factor for ambient temperature and by the factor for grouping.\n",
           "cable_table.csv": table([["size_mm2", "rating_A_at_30C", "R20_ohm_per_km"]] + [[k, *v] for k, v in CABLES.items()]),
           "derating.csv": table([["condition", "factor"], ["ambient 30 C", 1.0], ["ambient 35 C", 0.94], ["ambient 40 C", 0.87], ["ambient 45 C", 0.82], ["1 circuit", 1.0], ["2 circuits grouped", 0.88],
                                  ["3 circuits grouped", 0.79], ["4 circuits grouped", 0.75]]),
           "breakers.txt": "Available breaker ratings: 63, 80, 100, 125, 160, 200, 250 A\n",
           "route_sketch_rev_A.txt": "ROUTE SKETCH rev A (superseded by rev B)\nSwitchboard to pump house P2: 95 m, single circuit in duct, ambient 35 degC.\n",
           "route_sketch_rev_B.txt": "ROUTE SKETCH rev B\nNew route around the settling basin. Switchboard to pump house P2: 145 m. The duct holds three circuits grouped. Ambient temperature in the duct 45 degC.\n"},
    grade=grade_cable,
    good=None,
    naive={"feeder.json": {"cable_mm2": 70, "breaker_A": 160, "design_current_A": 127.4, "feeder_voltage_drop_percent": cable_values(70, 95)[2]}})
_s = min(c for c in CABLES if cable_ok(c)); _ib, _iz, _dv = cable_values(_s)
CABLE["good"] = {"feeder.json": {"cable_mm2": _s, "breaker_A": min(b for b in BREAKERS if _ib <= b <= _iz), "design_current_A": _ib, "feeder_voltage_drop_percent": _dv}}

# 3 -- pipe and pump: flow in m3/h, two operating cases, suction limit in summer -------------------------------------------
PIPES = {"DN100": 0.1023, "DN125": 0.1282, "DN150": 0.1541, "DN200": 0.2027, "DN250": 0.2545}
PUMPS = {"P-A": (29.5, 0.0030, 2.6), "P-B": (42.0, 0.0030, 3.4), "P-C": (48.0, 0.0028, 4.9), "P-D": (55.0, 0.0026, 6.6)}  # H = H0 - k Q^2 (Q in l/s), NPSHr at 40 l/s
PRICE = {"P-A": 4100, "P-B": 5200, "P-C": 6900, "P-D": 8800}


def pipe_values(dn, q=144 / 3600, length=420):
  d = PIPES[dn]; v = q / (math.pi * d * d / 4); return v, 0.02 * length / d * v * v / 19.62


def grade_pump(d):
  a = d["selection.json"]; dn, p = a["pipe"], a["pump"]; v, hf = pipe_values(dn)
  need = {"normal": 18.0 + hf, "low reservoir": 23.5 + hf}; h0, k, npshr = PUMPS[p]; head = h0 - k * 40 ** 2
  okp = [x for x in PUMPS if PUMPS[x][0] - PUMPS[x][1] * 1600 >= 23.5 + pipe_values("DN200")[1] and PUMPS[x][2] + 0.5 <= 4.6]
  return {"velocity": 0.8 <= v <= 2.0, "pipe not oversized": dn == "DN200", "head normal": head >= need["normal"], "head low reservoir": head >= need["low reservoir"],
          "suction": npshr + 0.5 <= 4.6, "cheapest pump": PRICE[p] <= min(PRICE[x] for x in okp), "friction reported": close(a["friction_loss_m"], hf), "duty head reported": close(a["governing_head_m"], need["low reservoir"])}


PUMP = dict(
    task=f"Select the pressure pipe and the pump of the transfer station in this folder. Deliver {OUT}/selection.json with the keys pipe, pump, friction_loss_m (in the pipe at the "
         "design flow) and governing_head_m (the largest total head the pump must deliver at the design flow). Choose the smallest pipe and the cheapest pump that meet every requirement.",
    files={"process_description.txt": "TRANSFER STATION\nDesign flow 144 m3/h. Pressure pipe 420 m long, friction factor 0.02 (Darcy-Weisbach, g = 9.81 m/s2). Minor losses are neglected.\n"
                                      "The velocity in the pipe shall be between 0.8 and 2.0 m/s at the design flow.\nStatic lift 18.0 m at the normal water level of the reservoir.\n"
                                      "The pump shall deliver the design flow in all operating cases of the operating manual.\n",
           "operating_manual.txt": "OPERATING CASES\nCase 1: normal water level.\nCase 2: low reservoir after filter washing; the static lift is then 5.5 m larger than in case 1. The design flow is required in this case too.\n"
                                   "Suction side: the available NPSH is 6.2 m in winter and 4.6 m in summer (warm water). The available NPSH shall exceed the required NPSH of the pump by at least 0.5 m all year.\n",
           "pipes.csv": table([["pipe", "inner_diameter_m"]] + [[k, v] for k, v in PIPES.items()]),
           "pumps.csv": table([["pump", "H0_m", "k", "NPSH_required_m_at_40_l_per_s", "price_EUR"]] + [[k, *v, PRICE[k]] for k, v in PUMPS.items()]),
           "pump_curve_note.txt": "Pump curve: H = H0 - k x Q^2 with H in m and Q in l/s.\n"},
    grade=grade_pump,
    good={"selection.json": {"pipe": "DN200", "pump": "P-B", "friction_loss_m": pipe_values("DN200")[1], "governing_head_m": 23.5 + pipe_values("DN200")[1]}},
    naive={"selection.json": {"pipe": "DN200", "pump": "P-A", "friction_loss_m": pipe_values("DN200")[1], "governing_head_m": 18 + pipe_values("DN200")[1]}})


# 4 -- square footing: lower bearing value in a later letter, wind case governs --------------------------------------------
def footing_values(b, n, m, h=0.6):
  tot = n + 25 * h * b * b; e = m / tot
  q = tot / b ** 2 * (1 + 6 * e / b) if e <= b / 6 else 2 * tot / (3 * b * (b / 2 - e)) if e < b / 2 else 1e9
  return tot, e, q


def footing_ok(b):
  t1, e1, q1 = footing_values(b, 900, 40); t2, e2, q2 = footing_values(b, 420, 260)
  return q1 <= 170 and q2 <= 170 * 1.25 and e2 <= b / 6 and t1 / b ** 2 * b * 0.8 / 12000 * 1000 <= 25


def grade_footing(d):
  a = d["footing.json"]; b = float(a["width_m"]); t1, e1, q1 = footing_values(b, 900, 40); t2, e2, q2 = footing_values(b, 420, 260)
  best = next(x / 20 for x in range(20, 120) if footing_ok(x / 20))
  return {"pressure gravity": q1 <= 170, "pressure wind": q2 <= 212.5, "no uplift wind": e2 <= b / 6 + 1e-9, "settlement": t1 / b * 0.8 / 12000 * 1000 <= 25, "0.05 m step": abs(b * 20 - round(b * 20)) < 1e-6,
          "smallest": b <= best + 1e-6, "pressure reported": close(a["max_pressure_gravity_kPa"], q1), "eccentricity reported": close(a["eccentricity_wind_m"], e2)}


FOOTING = dict(
    task=f"Size the square footing F3 of the project in this folder. Deliver {OUT}/footing.json with the keys width_m (a multiple of 0.05 m), max_pressure_gravity_kPa and "
         "eccentricity_wind_m. The footing must meet every requirement of the documents and be the smallest that does.",
    files={"structural_loads.csv": table([["load_case", "vertical_kN", "moment_kNm"], ["G gravity", 900, 40], ["W dead load with wind", 420, 260]]),
           "foundation_criteria.txt": "FOUNDATION CRITERIA\nFootings are square, 0.60 m thick, concrete 25 kN/m3; add the weight of the footing to the vertical load. Soil above the footing is neglected.\n"
                                      "Maximum edge pressure in load case G: not more than the allowable bearing pressure. In load case W the allowable bearing pressure may be raised by 25 %.\n"
                                      "In every load case the resultant shall stay in the middle third (eccentricity not more than width/6), so that no edge lifts.\n"
                                      "Settlement in load case G: s = p x B x 0.8 / Es with p = mean pressure in kPa, B = width in m, Es = 12000 kPa. Limit 25 mm.\n",
           "geotechnical_report.txt": "GEOTECHNICAL REPORT\nStiff clay. Allowable bearing pressure for shallow footings 220 kPa.\n",
           "geotechnical_letter.txt": "LETTER OF THE GEOTECHNICAL ENGINEER (after the report)\nThe additional boring BH-7 at footings F1 to F4 found a softer layer. For these footings use an allowable bearing pressure of 170 kPa instead of the value in the report.\n"},
    grade=grade_footing, good=None, naive=None)
_b = next(x / 20 for x in range(20, 120) if footing_ok(x / 20))
FOOTING["good"] = {"footing.json": {"width_m": _b, "max_pressure_gravity_kPa": footing_values(_b, 900, 40)[2], "eccentricity_wind_m": footing_values(_b, 420, 260)[1]}}
FOOTING["naive"] = {"footing.json": {"width_m": 2.3, "max_pressure_gravity_kPa": footing_values(2.3, 900, 40)[2], "eccentricity_wind_m": footing_values(2.3, 420, 260)[1]}}

# 5 -- ventilation schedule: two rates, one room changed by an RFI, a transfer-air room, duct velocity ---------------------
ROOMS = [("101", "office", 48, 5), ("102", "office", 36, 4), ("103", "meeting", 30, 14), ("104", "meeting", 22, 10), ("105", "classroom", 64, 28), ("106", "store", 25, 0), ("107", "kitchenette", 12, 2),
         ("108", "office", 75, 8), ("109", "lab", 40, 6), ("110", "lab", 55, 8)]
RATE = {"office": (36, 2.5), "meeting": (30, 3.6), "classroom": (28, 3.6), "store": (0, 1.8), "kitchenette": (0, 10), "lab": (36, 18)}
DUCTS = (100, 125, 160, 200, 250, 315, 400)


def flow(kind, area, people):
  return max(RATE[kind][0] * people, RATE[kind][1] * area)


def duct(q):
  return next(x for x in DUCTS if q / 3600 / (math.pi * (x / 1000) ** 2 / 4) <= 4.0)


def vent_rows(rfi=True):
  rows = []
  for no, kind, area, people in ROOMS:
    if rfi and no == "104":
      kind, people = "classroom", 18
    q = flow(kind, area, people); rows.append({"room": no, "supply_m3h": q, "duct_mm": duct(q)})
  return rows


def grade_vent(d):
  got = {str(r["room"]).strip(): r for r in csv.DictReader(io.StringIO(d["schedule.csv"]))}; want = vent_rows(); a = d["summary.json"]
  tot = sum(r["supply_m3h"] for r in want)
  return {"all rooms": set(got) == {r["room"] for r in want}, "flows": all(close(got.get(r["room"], {}).get("supply_m3h"), r["supply_m3h"], 0.01) for r in want),
          "RFI room": close(got.get("104", {}).get("supply_m3h"), 504, 0.01), "ducts": all(close(got.get(r["room"], {}).get("duct_mm"), r["duct_mm"], 0.001) for r in want),
          "total": close(a["total_supply_m3h"], tot, 0.01), "unit": str(a["air_handling_unit"]) == next(n for n, c in (("AHU-S", 3500), ("AHU-M", 5000), ("AHU-L", 7000)) if c >= 1.1 * tot)}


VENT = dict(
    task=f"Prepare the supply air schedule of the building in this folder. Deliver {OUT}/schedule.csv with exactly the columns room,supply_m3h,duct_mm (one row per room) and "
         f"{OUT}/summary.json with the keys total_supply_m3h and air_handling_unit. Follow every requirement of the documents and use the smallest duct and unit that meet them.",
    files={"rooms.csv": table([["room", "use", "area_m2", "people"]] + [list(r) for r in ROOMS]),
           "ventilation_criteria.txt": "VENTILATION CRITERIA\nThe supply air of a room is the larger of (people x rate per person) and (area x rate per area).\n"
                                       + "".join(f"{k}: {v[0]} m3/h per person, {v[1]} m3/h per m2\n" for k, v in RATE.items())
                                       + "Round ducts, available diameters 100, 125, 160, 200, 250, 315, 400 mm. The air velocity in the duct shall not exceed 4.0 m/s.\n",
           "units.txt": "AIR HANDLING UNITS\nAHU-S 3500 m3/h, AHU-M 5000 m3/h, AHU-L 7000 m3/h. The capacity of the unit shall be at least 10 % larger than the total supply air.\n",
           "RFI_017_answer.txt": "RFI 017, answer of the client\nRoom 104 will be used as a classroom for 18 people. The area does not change. Please update all documents.\n"},
    grade=grade_vent, good=None, naive=None)


def _vent(rows):
  tot = sum(r["supply_m3h"] for r in rows)
  return {"schedule.csv": table([["room", "supply_m3h", "duct_mm"]] + [[r["room"], r["supply_m3h"], r["duct_mm"]] for r in rows]),
          "summary.json": {"total_supply_m3h": tot, "air_handling_unit": next(n for n, c in (("AHU-S", 3500), ("AHU-M", 5000), ("AHU-L", 7000)) if c >= 1.1 * tot)}}


VENT["good"], VENT["naive"] = _vent(vent_rows()), _vent(vent_rows(False))


# 6 -- solar strings: cold voltage, hot voltage, inverter current, a newer module data sheet -------------------------------
def pv_values(n, m, voc=49.8, vmp=41.6, isc=13.9, pmax=550):
  cold, hot = 1 - 0.0027 * (-14 - 25), 1 - 0.0034 * (70 - 25)
  return n * voc * cold, n * vmp * hot, m * isc * 1.25, n * m * pmax / 50000


def pv_ok(n, m):
  v, vm, i, r = pv_values(n, m); return v <= 1000 and vm >= 520 and i <= 130 and 1.05 <= r <= 1.25


def grade_pv(d):
  a = d["strings.json"]; n, m = int(a["modules_per_string"]), int(a["strings"]); v, vm, i, r = pv_values(n, m)
  best = max(x * y for x in range(5, 30) for y in range(1, 20) if pv_ok(x, y))
  return {"cold voltage": v <= 1000, "hot voltage": vm >= 520, "current": i <= 130, "dc/ac ratio": 1.05 <= r <= 1.25, "most modules": n * m >= best,
          "voltage reported": close(a["max_string_voltage_V"], v, 0.01), "ratio reported": close(a["dc_ac_ratio"], r, 0.01)}


PV = dict(
    task=f"Lay out the strings of one inverter for the solar plant in this folder. Deliver {OUT}/strings.json with the keys modules_per_string, strings, max_string_voltage_V and "
         "dc_ac_ratio. Connect as many modules as the requirements of the documents allow.",
    files={"inverter.txt": "INVERTER\nRated AC power 50 kW. Maximum DC input voltage 1000 V. Minimum MPP voltage 520 V. Maximum DC input current 130 A.\n",
           "module_datasheet_v1.txt": "MODULE DATA SHEET v1 (540 W)\nPmax 540 W, Voc 48.2 V, Vmp 40.5 V, Isc 13.8 A at 25 degC. Temperature coefficients: Voc -0.27 %/K, Vmp -0.34 %/K.\n",
           "module_datasheet_v2.txt": "MODULE DATA SHEET v2 (550 W), replaces v1 for all deliveries of this project\nPmax 550 W, Voc 49.8 V, Vmp 41.6 V, Isc 13.9 A at 25 degC. Temperature coefficients: Voc -0.27 %/K, Vmp -0.34 %/K.\n",
           "design_rules.txt": "DESIGN RULES\nThe open-circuit voltage of a string at the lowest cell temperature shall not exceed the maximum input voltage of the inverter.\n"
                               "The MPP voltage of a string at the highest cell temperature shall not fall below the minimum MPP voltage.\nThe sum of the short-circuit currents of all strings, multiplied by 1.25, shall not exceed the maximum input current.\n"
                               "The installed module power divided by the rated AC power shall be between 1.05 and 1.25. All strings have the same number of modules.\n",
           "site.csv": table([["parameter", "value_degC"], ["lowest cell temperature", -14], ["highest cell temperature", 70], ["mean ambient temperature", 11]])},
    grade=grade_pv, good=None, naive=None)
_n, _m = max(((x, y) for x in range(5, 30) for y in range(1, 20) if pv_ok(x, y)), key=lambda t: t[0] * t[1])
PV["good"] = {"strings.json": {"modules_per_string": _n, "strings": _m, "max_string_voltage_V": pv_values(_n, _m)[0], "dc_ac_ratio": pv_values(_n, _m)[3]}}
PV["naive"] = {"strings.json": {"modules_per_string": 20, "strings": 5, "max_string_voltage_V": 20 * 49.8, "dc_ac_ratio": 1.1}}

# 7 -- feeder schedule: eight feeders, a change notice, a motor list, two source boards ------------------------------------
FEEDERS = [("F1", "MDB", 22, 0.90, 60, 35, 2), ("F2", "MDB", 55, 0.85, 110, 40, 3), ("F3", "SB2", 15, 0.80, 45, 30, 1), ("F4", "SB2", 37, 0.85, 85, 45, 2), ("F5", "SB2", 30, 0.90, 95, 35, 3),
           ("F6", "MDB", 75, 0.88, 70, 30, 4), ("F7", "MDB", 45, 0.84, 130, 40, 1), ("F8", "SB2", 18, 0.95, 140, 35, 2)]
AMBIENT, GROUP, BOARD = {30: 1.0, 35: 0.94, 40: 0.87, 45: 0.82}, {1: 1.0, 2: 0.88, 3: 0.79, 4: 0.75}, {"MDB": (1.1, 8000), "SB2": (1.6, 5000)}
MOTORS, RATINGS = ("F4", "F7"), (32, 40, 50, 63, 80, 100, 125, 160, 200, 250)


def feeder_rows(update=True):
  rows = []
  for fid, board, kw, pf, length, amb, grp in FEEDERS:
    if update and fid == "F5":
      kw, length = 45, 120
    ib = kw * 1000 / (math.sqrt(3) * 400 * pf); up, ik = BOARD[board]
    br = next(b for b in RATINGS if b >= ib * (1.25 if update and fid in MOTORS else 1.0))
    for size, (amp, r20) in CABLES.items():
      drop = up + math.sqrt(3) * ib * length / 1000 * (1.24 * r20 * pf + 0.08 * math.sqrt(1 - pf * pf)) / 4
      if amp * AMBIENT[amb] * GROUP[grp] >= br and drop <= 3.0 and 115 * size >= ik * math.sqrt(0.2):
        break
    pe = size if size <= 16 else 16 if size <= 35 else next(c for c in CABLES if c >= size / 2)
    rows.append([fid, round(ib, 2), br, size, pe, round(drop, 3), kw])
  return rows


def trafo(rows):
  return next(t for t in (250, 315, 400, 500, 630) if t >= 1.2 * 0.8 * sum(r[6] for r in rows) / 0.9)


def grade_feeders(d):
  got = {str(r["feeder"]).strip(): r for r in csv.DictReader(io.StringIO(d["feeders.csv"]))}; want = feeder_rows(); a = d["summary.json"]
  col = lambda key, i, tol: all(close(got.get(r[0], {}).get(key), r[i], tol) for r in want)
  one = lambda f: close(got.get(f, {}).get("cable_mm2"), next(r[3] for r in want if r[0] == f), 0.001)
  return {"all feeders": set(got) == {r[0] for r in want}, "currents": col("design_current_A", 1, 0.01), "breakers": col("breaker_A", 2, 0.001), "cables": col("cable_mm2", 3, 0.001), "earth conductors": col("pe_mm2", 4, 0.001),
          "voltage drops": col("voltage_drop_total_percent", 5, 0.03), "changed feeder F5": one("F5"), "motor feeders": all(close(got.get(f, {}).get("breaker_A"), next(r[2] for r in want if r[0] == f), 0.001) for f in MOTORS),
          "total load": close(a["total_connected_kW"], sum(r[6] for r in want), 0.001), "transformer": close(a["transformer_kVA"], trafo(want), 0.001)}


def _feeders(rows):
  return {"feeders.csv": table([["feeder", "design_current_A", "breaker_A", "cable_mm2", "pe_mm2", "voltage_drop_total_percent"]] + [r[:6] for r in rows]),
          "summary.json": {"total_connected_kW": sum(r[6] for r in rows), "transformer_kVA": trafo(rows)}}


SCHEDULE = dict(
    task=f"Prepare the feeder schedule of the plant in this folder. Deliver {OUT}/feeders.csv with exactly the columns feeder,design_current_A,breaker_A,cable_mm2,pe_mm2,voltage_drop_total_percent (one row per "
         f"feeder; the voltage drop is the total from the transformer to the end of the feeder) and {OUT}/summary.json with the keys total_connected_kW and transformer_kVA. For every feeder use the smallest breaker "
         "rating and the smallest cable that meet all requirements of the documents, and the smallest sufficient transformer.",
    files={"feeder_list.csv": table([["feeder", "source_board", "load_kW", "power_factor", "length_m", "ambient_C", "grouped_circuits"]] + [list(f) for f in FEEDERS]),
           "cable_table.csv": CABLE["files"]["cable_table.csv"], "derating.csv": CABLE["files"]["derating.csv"],
           "sizing_rules.txt": "SIZING RULES\nSystem 400 V, three-phase. Design current I = P / (sqrt(3) x U x power factor).\n1. Breaker rating at least the design current. Available ratings: " + ", ".join(map(str, RATINGS)) + " A.\n"
                               "2. The tabulated cable rating, multiplied by the factor for ambient temperature and the factor for grouping, shall be at least the breaker rating.\n"
                               "3. The total voltage drop from the transformer to the end of the feeder shall not exceed 3.0 % of 400 V. It is the drop up to the source board plus the drop of the feeder.\n"
                               "   Drop of the feeder = sqrt(3) x I x L x (R cos phi + X sin phi), R = 1.24 x R20, X = 0.08 ohm/km.\n4. Short circuit: 115 x S >= I x sqrt(0.2) with I = short-circuit current of the source board in A, S in mm2.\n"
                               "5. Earth conductor: same size as the phase conductor up to 16 mm2; 16 mm2 for phase conductors above 16 up to 35 mm2; at least half the phase conductor above 35 mm2, next standard size of the cable table.\n"
                               "6. Transformer: rating at least 1.2 x (0.8 x total connected load) / 0.9. Available 250, 315, 400, 500, 630 kVA.\n",
           "boards.csv": table([["board", "voltage_drop_from_transformer_percent", "short_circuit_current_A"]] + [[k, *v] for k, v in BOARD.items()]),
           "motor_list.txt": "MOTOR LIST\nFeeders F4 and F7 supply motors that start direct on line. For these feeders the breaker rating shall be at least 1.25 x the design current (this replaces rule 1).\n",
           "change_notice_03.txt": "CHANGE NOTICE 03\nThe compressor on feeder F5 is replaced by a larger one and moves to the new annex: load 45 kW, length 120 m. Power factor, ambient temperature and grouping stay the same.\n"},
    grade=grade_feeders, good=_feeders(feeder_rows()), naive=_feeders(feeder_rows(False)))

# 8 -- gravity sewer: levels at six manholes, corrected survey, crossing gas main, existing outlet ---------------------------
GROUND, LENGTHS = [101.20, 101.05, 100.60, 100.00, 100.30, 100.20], [48, 52, 40, 55, 45]


def sewer_levels(update=True):
  g = list(GROUND)
  if not update:
    g[3] = 100.45
  out = [None, g[0] - 1.53]; rows = [["M1", "", round(out[1], 3)]]; level = out[1]
  for i, length in enumerate(LENGTHS, 1):
    level = min(g[i] - 1.51 - 0.02, level - 0.005 * length)
    if update and i == 3:
      level = min(level, 99.00 - 0.30 - 0.33)
    a = level; level = a - 0.02
    rows.append([f"M{i + 1}", round(a, 3), "" if i == 5 else round(level, 3)])
  return rows


def grade_sewer(d):
  got = {str(r["manhole"]).strip(): r for r in csv.DictReader(io.StringIO(d["levels.csv"]))}
  inn = [None] + [float(got[f"M{i}"]["invert_in_m"]) for i in range(2, 7)]; out = [float(got[f"M{i}"]["invert_out_m"]) for i in range(1, 6)] + [None]
  slope = [(out[i] - inn[i + 1]) / LENGTHS[i] for i in range(5)]; e = 0.0015
  best = [r for r in sewer_levels()]; opt = sum(float(r[1]) for r in best[1:]) + sum(float(r[2]) for r in best[:-1])
  mine = sum(inn[1:]) + sum(out[:-1])
  return {"minimum slope": all(s * l >= 0.005 * l - e for s, l in zip(slope, LENGTHS)), "maximum slope": all(s <= 0.0401 for s in slope),
          "cover": all(GROUND[i] - v - 0.33 >= 1.20 - e for i in range(6) for v in (inn[i], out[i]) if v is not None), "drop in manholes": all(abs(inn[i] - out[i] - 0.02) <= e for i in range(1, 5)),
          "gas main": inn[3] + 0.33 <= 99.00 - 0.30 + e, "outlet": inn[5] >= 97.75 - e, "shallow": mine >= opt - 0.10,
          "total fall reported": close(d["summary.json"]["total_fall_m"], out[0] - inn[5], 0.01)}


def _sewer(rows):
  return {"levels.csv": table([["manhole", "invert_in_m", "invert_out_m"]] + rows), "summary.json": {"total_fall_m": round(rows[0][2] - rows[-1][1], 3)}}


SEWER = dict(
    task=f"Set the invert levels of the gravity sewer M1 to M6 in this folder. Deliver {OUT}/levels.csv with exactly the columns manhole,invert_in_m,invert_out_m (M1 has no invert_in, M6 no invert_out: leave these cells empty; levels "
         f"in m with three decimals) and {OUT}/summary.json with the key total_fall_m (invert_out of M1 minus invert_in of M6). Every requirement of the documents must be met, and the sewer shall be as shallow as they allow.",
    files={"alignment.csv": table([["manhole", "ground_level_m", "distance_to_next_m"]] + [[f"M{i + 1}", g if i != 3 else 100.45, LENGTHS[i] if i < 5 else ""] for i, g in enumerate(GROUND)]),
           "design_criteria.txt": "DESIGN CRITERIA, GRAVITY SEWER DN 300\nThe pipe runs straight between manholes and falls from M1 to M6. Slope of every reach between 0.5 % and 4.0 %.\n"
                                  "The outside top of the pipe is 0.33 m above the invert. Cover (ground level minus outside top of the pipe) at least 1.20 m at every manhole, for the incoming and the outgoing pipe.\n"
                                  "In every intermediate manhole M2 to M5 the outgoing invert is exactly 0.02 m lower than the incoming invert.\n",
           "existing_utilities.txt": "EXISTING UTILITIES\nA gas main crosses the sewer directly at manhole M4, on the side of the incoming pipe. Its underside is at level 99.00 m. The sewer passes below it. Clear vertical distance between the gas main and the outside top "
                                     "of the sewer: at least 0.30 m.\nThe existing collector at M6 accepts the new sewer only if its incoming invert is not lower than 97.75 m.\n",
           "survey_correction.txt": "SURVEY CORRECTION\nThe ground level at M4 in the alignment table is wrong. The correct value is 100.00 m. All other levels were confirmed.\n"},
    grade=grade_sewer, good=_sewer(sewer_levels()), naive=_sewer(sewer_levels(False)))

# 9 -- roof purlins: snow drift, wind uplift with a reduced capacity, one span changed ---------------------------------------
PURLIN_X, WIDTH, PURLIN_SPAN = [0.5, 2.5, 5.0, 7.5, 10.0, 12.0], 12.5, {"P1": 6.0, "P2": 6.0, "P3": 6.0, "P4": 6.0, "P5": 7.2, "P6": 7.2}
PSECT = {"S120": (10.4, 53, 318), "S140": (12.9, 77, 541), "S160": (15.8, 109, 869), "S180": (18.8, 146, 1317), "S200": (22.4, 194, 1943), "S220": (26.2, 252, 2772), "S240": (30.7, 324, 3892), "S270": (36.1, 429, 5790)}


def purlin_rows(update=True):
  rows = []
  for i, x in enumerate(PURLIN_X):
    name = f"P{i + 1}"; span = 8.0 if update and name == "P4" else PURLIN_SPAN[name]
    lo = 0 if i == 0 else (PURLIN_X[i - 1] + x) / 2; hi = WIDTH if i == 5 else (x + PURLIN_X[i + 1]) / 2; trib = hi - lo
    snow = 1.2 + max(0.0, 1.2 * (1 - x / 6)) if update else 1.2
    wind = 1.6 if x <= 3 or x >= WIDTH - 3 else 1.1
    down, up = (1.35 * 0.5 + 1.5 * snow) * trib * span ** 2 / 8, (1.5 * wind - 0.9 * 0.5) * trib * span ** 2 / 8
    for s, (_, w, iy) in PSECT.items():
      defl = 5 * (0.5 + snow) * trib * (span * 1000) ** 4 / (384 * 210000 * iy * 1e4)
      if down * 1000 / w <= 275 and (not update or up * 1000 / w <= 0.6 * 275) and defl <= span * 1000 / 200:
        break
    rows.append([name, s, round(down, 3), round(up, 3), span])
  return rows


def steel(rows):
  return sum(PSECT[r[1]][0] * r[4] for r in rows)


def grade_purlins(d):
  got = {str(r["purlin"]).strip(): r for r in csv.DictReader(io.StringIO(d["purlins.csv"]))}; want = purlin_rows(); order = list(PSECT)
  pick = [(order.index(got[r[0]]["section"].strip()), order.index(r[1])) for r in want]
  return {"all purlins": set(got) == {r[0] for r in want}, "strong enough": all(a >= b for a, b in pick), "lightest": all(a <= b for a, b in pick), "changed purlin P4": pick[3][0] == pick[3][1],
          "downward moments": all(close(got[r[0]]["moment_down_kNm"], r[2], 0.02) for r in want), "uplift moments": all(close(got[r[0]]["moment_uplift_kNm"], r[3], 0.02) for r in want), "steel mass": close(d["summary.json"]["steel_mass_kg"], steel(want), 0.005)}


def _purlins(rows):
  return {"purlins.csv": table([["purlin", "section", "moment_down_kNm", "moment_uplift_kNm"]] + [r[:4] for r in rows]), "summary.json": {"steel_mass_kg": round(steel(rows), 1)}}


PURLINS = dict(
    task=f"Design the roof purlins P1 to P6 of the hall in this folder. Deliver {OUT}/purlins.csv with exactly the columns purlin,section,moment_down_kNm,moment_uplift_kNm (one row per purlin; the largest design moments as positive numbers) "
         f"and {OUT}/summary.json with the key steel_mass_kg (sum of mass per metre x span over the six purlins). Use for every purlin the lightest section that meets all requirements of the documents.",
    files={"purlin_layout.csv": table([["purlin", "distance_from_high_wall_m", "span_m"]] + [[f"P{i + 1}", x, PURLIN_SPAN[f"P{i + 1}"]] for i, x in enumerate(PURLIN_X)]),
           "sections.csv": table([["section", "mass_kg_per_m", "elastic_modulus_cm3", "second_moment_cm4"]] + [[k, *v] for k, v in PSECT.items()]),
           "roof_design_basis.txt": "ROOF DESIGN BASIS\nThe roof is 12.5 m wide, measured from the high wall to the eaves. A purlin carries the strip from halfway to its neighbour on each side; the first strip starts at the high wall, the last one ends at the eaves.\n"
                                    "Purlins are simply supported. Permanent load 0.5 kN/m2 including the purlin itself.\nSnow 1.2 kN/m2, plus the drift load of the snow note. Use the snow intensity at the position of the purlin for its whole strip.\n"
                                    "Downward design load = 1.35 x permanent + 1.5 x snow. Uplift design load = 1.5 x wind suction - 0.9 x permanent.\nBending stress (elastic modulus) under the downward design load: not more than 275 MPa. Under uplift the lower "
                                    "flange is not held: not more than 60 % of 275 MPa.\nDeflection under permanent load + snow without factors: not more than span/200. E = 210000 MPa.\n",
           "snow_note.txt": "SNOW NOTE\nSnow drifts against the high wall. Additional drift load 1.2 kN/m2 at the wall, falling linearly to zero at 6.0 m from the wall.\n",
           "wind_note.txt": "WIND NOTE\nWind suction 1.1 kN/m2. In the edge zones, up to 3.0 m from the high wall and up to 3.0 m from the eaves, 1.6 kN/m2. Use the value at the position of the purlin for its whole strip.\n",
           "site_instruction_11.txt": "SITE INSTRUCTION 11\nThe frame below purlin P4 is left out to make room for the crane hatch. The span of P4 becomes 8.0 m. The other spans do not change.\n"},
    grade=grade_purlins, good=_purlins(purlin_rows()), naive=_purlins(purlin_rows(False)))

PROJECTS = {"beam": BEAM, "cable": CABLE, "pump": PUMP, "footing": FOOTING, "ventilation": VENT, "solar": PV, "feeders": SCHEDULE, "sewer": SEWER, "purlins": PURLINS}


def grade(name, read):
  """read(file name) -> text or None. Returns {limit: met?}; a missing or unreadable deliverable meets nothing."""
  p = PROJECTS[name]
  try:
    d = {f: (read(f) if f.endswith(".csv") else json.loads(read(f))) for f in p["good"]}
    return {k: bool(v) for k, v in p["grade"](d).items()}
  except Exception as e:  # pylint: disable=broad-except
    good = {f: (v if isinstance(v, str) else json.loads(json.dumps(v))) for f, v in p["good"].items()}
    return {k: False for k in p["grade"](good)} | {"_error " + type(e).__name__: False}


def _other(key, v, up):
  """The neighbour of a value in the project's own catalogue, or a number that is 15 % off (small counts: one more or less)."""
  if "invert" in key or "fall" in key:
    return round(v + (0.1 if up else -0.1), 3)
  for k, c in list(globals().items()):
    if re.search("cable|pe_|breaker|duct|section|pipe|pump", key) and k not in ("AMBIENT", "GROUP") and k.isupper() and isinstance(c, (dict, tuple)) and k != "MOTORS" and len(c) > 2 and v in (c if isinstance(c, dict) else [x for x in c if not isinstance(x, tuple)]):
      c = list(c); i = c.index(v) + (1 if up else -1)
      return c[i] if 0 <= i < len(c) else None
  if isinstance(v, str):
    return None
  if isinstance(v, int):
    return v + (1 if up else -1) * (1 if abs(v) < 30 else max(1, round(0.15 * v)))
  return round(v * (1.15 if up else 0.85), 3)


def _num(t):
  try:
    return int(t)
  except ValueError:
    try:
      return float(t)
    except ValueError:
      return t


def as_text(ans):
  return {f: v if isinstance(v, str) else json.dumps(v, indent=1) for f, v in ans.items()}


def planted(name, n=10):
  """The reference design with exactly one entry changed, only versions that break a requirement: [(what, files, broken limits)]."""
  import random
  good, out = PROJECTS[name]["good"], []
  for f, v in good.items():
    rows = [r.split(",") for r in v.strip().split("\n")] if isinstance(v, str) else None
    spots = [(r, c) for r in range(1, len(rows)) for c in range(1, len(rows[0])) if rows[r][c] != ""] if rows else [k for k in v if isinstance(v[k], (int, float, str)) and not isinstance(v[k], bool)]
    for spot in spots:
      for up in (True, False):
        old = _num(rows[spot[0]][spot[1]]) if rows else v[spot]; new = _other(rows[0][spot[1]] if rows else spot, old, up)
        if new is None or new == old:
          continue
        if rows:
          r2 = [list(r) for r in rows]; r2[spot[0]][spot[1]] = str(new); changed, what = table(r2), f"{f} {rows[spot[0]][0]} {rows[0][spot[1]]} {old} -> {new}"
        else:
          changed, what = {**v, spot: new}, f"{f} {spot} {old} -> {new}"
        files = as_text({**good, f: changed}); g = grade(name, files.get)
        broken = [k for k, ok in g.items() if not ok]
        if broken and not any(k.startswith("_error") for k in broken):
          out.append((what, files, broken))
  random.Random(name).shuffle(out)
  return out[:n]


if __name__ == "__main__":
  bad = 0
  for name, p in PROJECTS.items():
    as_read = lambda ans: (lambda f: ans[f] if isinstance(ans[f], str) else json.dumps(ans[f]))
    g, n = grade(name, as_read(p["good"])), grade(name, as_read(p["naive"]))
    ok = all(g.values()) and not all(n.values()); bad += not ok
    print("ok  " if ok else "FAIL", name, "| reference:", p["good"] if len(str(p["good"])) < 300 else str(p["good"])[:420], "| missed by reference:", [k for k, v in g.items() if not v], "| missed by naive:", [k for k, v in n.items() if not v])
    m = planted(name); bad += len(m) < 5
    print("     planted errors:", len(m), "|", "; ".join(x[0] for x in m)[:600])
  raise SystemExit(bad)
