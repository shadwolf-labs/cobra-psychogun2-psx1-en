"""Whole script -> script/Psychogun2_script.xlsx (not in git).  python tools/export_script.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import balloons, insert, paths, programs
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
S = os.path.join(paths.ROOT, "script"); wb = Workbook(); ws = wb.active; ws.title = "Balloons"
def sheet(ws, head, rows, widths):
    ws.append(head)
    for r in rows: ws.append(r)
    for c, w in zip("ABCDEFG", widths): ws.column_dimensions[c].width = w
    for c in ws[1]: c.font = Font(bold=True)
    for row in ws.iter_rows(min_row=2):
        for c in row: c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "A2"
read = lambda f: [l.rstrip("\n").split("\t") for l in open(os.path.join(S, f), encoding="utf8")]
rows = [(a[0], a[1], b[1]) for a, b in zip(read("ja/balloons.tsv"), read("balloons.tsv")) if a[0] == b[0]]; assert len(rows) == 430
where = [", ".join(sorted({f"chapter {u[0]}, page {u[1]}, panel {u[2]}" for u in b["uses"]})) for b in balloons.all_balloons()]
sheet(ws, ["No.", "Japanese", "English", "Where used"], [[int(r[0]), r[1], r[2], where[int(r[0])]] for r in rows], (6, 55, 65, 34))
M = json.load(open(os.path.join(S, "menus.json"), encoding="utf8")); J = json.load(open(os.path.join(S, "ja", "menus.json"), encoding="utf8"))
R = [["Title", "", M["title"][0]], ["Miss Madow's room, balloon", J["balloon"], M["balloon"].replace("|", " ")]]
R += [["Option screen", a, b[2]] for a, b in zip(J["option"], M["option"])] + [["Miss Madow's room, name list", a, b] for a, b in zip(J["names"], M["names"])]
R += [["Encyclopedia", J["ency"][k], e["title"] + "\n" + e["text"]] for k, e in M["ency"].items()]
R += [[f"Animated balloon, chapter {k[0]}", v[0], v[1].replace("|", " ")] for k, v in insert.PLACES.items()]
R += [["Opening credit", programs.CREDIT_JA, " / ".join(t[0].title() for t in programs.CREDIT_EN)]]
R += [["Memory card messages", a, b] for a, b in programs.MSG.items()]
sheet(wb.create_sheet("Menus"), ["Where used", "Japanese", "English"], R, (30, 60, 75))
wb.save(os.path.join(S, "Psychogun2_script.xlsx")); print(len(rows), "balloons,", len(R), "menu texts")
