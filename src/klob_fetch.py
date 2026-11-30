"""Read the GPS Klobuchar alpha/beta from the header of the daily BKG broadcast navigation file (open data).

Only the first 20 kB of each gzipped file are downloaded; the header is at the start.
Usage: python src/klob_fetch.py START END OUT.json
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import sys
import urllib.request
import zlib

sys.path.insert(0, os.path.dirname(__file__))
from klobuchar import parse_header  # noqa: E402

U = "https://igs.bkg.bund.de/root_ftp/IGS/BRDC/{y}/{doy:03d}/BRDC00IGS_R_{y}{doy:03d}0000_01D_MN.rnx.gz"


def header_from_gzip_prefix(raw):
    return zlib.decompressobj(31).decompress(raw).decode(errors="ignore")


def one(d, tries=3):
    y, doy = d.year, d.timetuple().tm_yday
    err = None
    for _ in range(tries):
        try:
            r = urllib.request.Request(U.format(y=y, doy=doy), headers={"Range": "bytes=0-20000"})
            out = parse_header(header_from_gzip_prefix(urllib.request.urlopen(r, timeout=60).read()))
            return f"{y}{doy:03d}", out
        except Exception as e:  # network errors are recorded, not fatal
            err = str(e)
    return f"{y}{doy:03d}", {"err": err}


def main(argv):
    a, b = (dt.date.fromisoformat(x) for x in argv[:2])
    days = [a + dt.timedelta(i) for i in range((b - a).days + 1)]
    with cf.ThreadPoolExecutor(8) as ex:
        res = dict(ex.map(one, days))
    with open(argv[2], "w") as fh:
        json.dump(res, fh)
    print(len(res), "days; missing coefficients:", [k for k, v in res.items() if "GPSA" not in v or "GPSB" not in v][:10])


if __name__ == "__main__":
    main(sys.argv[1:])
