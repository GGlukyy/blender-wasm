# 13. 12. (5.3.1 fix 443a31c82cc "JPEG writes invalid ICC profile chunk"): save a 16x16 image as JPEG, parse the APP2
# ICC_PROFILE segments (seq/count/length + profile header size field vs data). Web = desktop 5.3.1.
import bpy, os, struct, hashlib, tempfile

def run():
    sc = bpy.context.scene
    img = bpy.data.images.new("icc", 16, 16); img.generated_color = (0.8, 0.3, 0.1, 1)
    sc.render.image_settings.file_format = 'JPEG'
    p = os.path.join(tempfile.gettempdir(), "icc_test.jpg")
    img.save_render(p, scene=sc)
    b = open(p, "rb").read()
    i = 2; segs = []
    while i + 4 <= len(b) and b[i] == 0xFF:
        m = b[i + 1]; ln = struct.unpack(">H", b[i + 2:i + 4])[0]; d = b[i + 4:i + 2 + ln]
        if m == 0xE2 and d[:12] == b"ICC_PROFILE\0":
            segs.append((d[12], d[13], d[14:]))
        if m == 0xDA:
            break
        i += 2 + ln
    prof = b"".join(s[2] for s in sorted(segs))
    hdr = struct.unpack(">I", prof[:4])[0] if len(prof) >= 4 else -1
    valid = bool(segs) and all(s[1] == len(segs) for s in segs) and hdr == len(prof)
    print("OPS JICC segs=%d prof=%d hdr=%d valid=%s md5=%s" % (len(segs), len(prof), hdr, valid, hashlib.md5(prof).hexdigest()[:8]), flush=True)

try:
    run()
except Exception as e:
    print("OPS JICC error", repr(e), flush=True)
print("OPS_DONE", flush=True)
