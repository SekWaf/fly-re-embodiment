"""Check the literature helper's numbers against the papers' own data files (plain zip/xml reader, no extra package)."""
import zipfile, re, numpy as np, scipy.io as sio
import xml.etree.ElementTree as ET
D = "runs/brain-audit/lit/nav_data/"; NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}; RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
def col(s): 
    n = 0
    for ch in re.match(r"[A-Z]+", s)[0]: n = n * 26 + ord(ch) - 64
    return n - 1
class Book:
    def __init__(self, f):
        self.z = zipfile.ZipFile(D + f); self.ss = []
        if "xl/sharedStrings.xml" in self.z.namelist(): self.ss = ["".join(t.text or "" for t in s.iter("{%s}t" % NS["a"])) for s in ET.fromstring(self.z.read("xl/sharedStrings.xml")).findall("a:si", NS)]
        rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(self.z.read("xl/_rels/workbook.xml.rels"))}
        self.names = {s.get("name"): rel[s.get(RID)] for s in ET.fromstring(self.z.read("xl/workbook.xml")).find("a:sheets", NS)}
    def rows(self, n):
        t = self.names[n]; out = []
        for r in ET.fromstring(self.z.read(t.lstrip("/") if t.startswith("/") else "xl/" + t)).iter("{%s}row" % NS["a"]):
            q = {}
            for c in r.findall("a:c", NS):
                v = c.find("a:v", NS)
                if v is not None and v.text is not None: q[col(c.get("r"))] = self.ss[int(v.text)] if c.get("t") == "s" else (v.text if c.get("t") == "str" else float(v.text))
            out.append([q.get(i) for i in range(max(q) + 1)] if q else [])
        return out
if __name__ == "__main__":
    M, L = Book("mussells_source.xlsx"), Book("lanz_source.xlsx"); print(list(M.names)); print(list(L.names))
    for b, n in ((M, "ED_Fig_6e"), (M, "Fig_3d"), (M, "Fig_5h"), (M, "ED_Fig_7b"), (L, "Fig 1f"), (L, "Fig 1g")):
        r = b.rows(n); print("==", n, len(r), "rows"); [print([x if not isinstance(x, float) else round(x, 2) for x in q[:12]]) for q in r[:6]]
    m = sio.loadmat(D + "ConjDataBridge.mat"); print({k: (v.shape, v.dtype) for k, v in m.items() if k[0] != "_"})
