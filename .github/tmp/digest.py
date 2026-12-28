import hashlib, io, sys, zipfile
# Digests of the app's code and files, comparable between an .aab and the .apks set made from one.
def entries(path):
    z = zipfile.ZipFile(path)
    if path.endswith('.aab'):
        for n in z.namelist():
            if n.endswith('/'): continue
            if n.startswith('base/dex/'): yield 'code', n[9:], z.read(n)
            elif n.startswith('base/assets/'): yield 'app files', n[12:], z.read(n)
            elif n.startswith('cosmeticsfullsetpack/assets/'): yield 'cosmetics', n[28:], z.read(n)
    else:
        for inner, group in (('splits/base-master.apk', 'app files'), ('asset-slices/cosmeticsfullsetpack-master.apk', 'cosmetics')):
            a = zipfile.ZipFile(io.BytesIO(z.read(inner)))
            for n in a.namelist():
                if n.endswith('/'): continue
                if n.startswith('assets/'): yield group, n[7:], a.read(n)
                elif group == 'app files' and '/' not in n and n.endswith('.dex'): yield 'code', n, a.read(n)
groups = {}
for g, n, data in entries(sys.argv[1]):
    if n == 'capacitor.config.json' or n.startswith('dexopt/'): print('left out:', n); continue
    groups.setdefault(g, []).append(hashlib.sha256(data).hexdigest() + '  ' + n)
for g in sorted(groups):
    lines = sorted(groups[g], key=lambda l: l[66:])
    print(f'DIGEST {g}: {len(lines)} files {hashlib.sha256(chr(10).join(lines).encode()).hexdigest()}')
    if len(sys.argv) > 2: open(sys.argv[2] + '-' + g.replace(' ', '-') + '.txt', 'w').write('\n'.join(lines) + '\n')
