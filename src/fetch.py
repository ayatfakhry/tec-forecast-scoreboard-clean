"""Download ESA/ESOC final global ionosphere maps (IONEX, open, no login) into data/.

Usage: python src/fetch.py START END [OUT_DIR] [FILE_NAME_TEMPLATE]

The default template is the ESA final product. Another ESA product (for example the rapid maps, to use
with `score.py --history-data`) can be given as a file name template with {y} and {doy}; check the exact
name in the product folder first, it is not verified here.
"""
import concurrent.futures as cf
import datetime as dt
import os
import sys
import urllib.request

FOLDER = "https://navigation-office.esa.int/products/gnss-products/{wk}/"
FINAL = "ESA0OPSFIN_{y}{doy}0000_01D_02H_GIM.INX.gz"


def gps_week(d):
    return (d - dt.date(1980, 1, 6)).days // 7


def get(d, out="data", tries=3, template=FINAL):
    y, doy = d.year, d.timetuple().tm_yday
    p = os.path.join(out, f"{y}{doy:03d}.INX.gz")
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return p
    err = None
    for _ in range(tries):
        try:
            url = FOLDER.format(wk=gps_week(d)) + template.format(y=y, doy=f"{doy:03d}")
            with urllib.request.urlopen(url, timeout=60) as r:
                blob = r.read()
            with open(p + ".part", "wb") as fh:
                fh.write(blob)
            os.replace(p + ".part", p)
            return p
        except Exception as e:  # recorded and reported, the run continues
            err = e
    return f"FAIL {d} {err}"


if __name__ == "__main__":
    a, b = (dt.date.fromisoformat(x) for x in sys.argv[1:3])
    out = sys.argv[3] if len(sys.argv) > 3 else "data"
    template = sys.argv[4] if len(sys.argv) > 4 else FINAL
    os.makedirs(out, exist_ok=True)
    days = [a + dt.timedelta(i) for i in range((b - a).days + 1)]
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda d: get(d, out, template=template), days))
    print(sum(not r.startswith("FAIL") for r in res), "ok;", [r for r in res if r.startswith("FAIL")][:5])
