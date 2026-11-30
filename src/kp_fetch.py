"""Download the GFZ Potsdam Kp index file (open data, CC BY 4.0) used by `score.py --kp`.

Usage: python src/kp_fetch.py [OUT]   (default data/kp.txt)
"""
import os
import sys
import urllib.request

URL = "https://kp.gfz-potsdam.de/app/files/Kp_ap_since_1932.txt"

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "data/kp.txt"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    urllib.request.urlretrieve(URL, out)
    print("wrote", out, os.path.getsize(out), "bytes")
