"""Take only the needed files out of NFSMW2012_Library.zip (242,000 files, about 3 GB unpacked).
Usage: python -I extract_library.py <NFSMW2012_Library.zip> <out folder> <regex on the path in the zip>
Run it again with another regex to add files; files already there are skipped. The out folder is then the "Game library"."""
import os, re, sys, zipfile
src, out, rx = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
n = k = 0
with zipfile.ZipFile(src) as z:
    for i in z.infolist():
        if i.is_dir() or not rx.search(i.filename): continue
        if os.path.exists(os.path.join(out, i.filename)): k += 1; continue
        z.extract(i, out); n += 1
print('extracted %d, already there %d' % (n, k))
