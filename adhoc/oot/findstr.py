import sys, struct, re
img = open(sys.argv[1], 'rb').read()
pat = sys.argv[2].encode()
for m in re.finditer(re.escape(pat), img):
    s = m.start()
    b = s
    while b > 0 and img[b-1] >= 0x20 and img[b-1] < 0x7f: b -= 1
    e = img.index(b'\0', s)
    print('%x  %r' % (b, img[b:e][:120]))
