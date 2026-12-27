#!/usr/bin/env python3
"""shfuzz_q11.py <wgsl-cache.json> <out.json>: list for ?wgslsub= that rounds the ray tracing radiance like the R11G11B10 textures of the desktop (towards zero, 6/6/5 bits).
The web keeps it in RGBA16F (eevee_defines.hh, fast GI resolve needs read_write), which is more exact: up to 8 % brighter at soft edges. With the rounding web = desktop to 1-2 % of pixels,
so shfuzz can see real differences behind it."""
import json, re, sys
FN = '\nfn qst11_%s(v: vec4<f32>) -> vec4<f32> { let s = exp2(floor(log2(max(v.xyz, vec3<f32>(6.1e-5)))) - vec3<f32>(6.0, 6.0, 5.0)); return vec4<f32>(floor(v.xyz / s) * s, v.w); }\n'
def strings(o): return [o] if isinstance(o, str) else [s for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else ()) for s in strings(v)]
decl, store = {}, {}
# every image of RAYTRACE_RADIANCE_FORMAT / SUBSURFACE_RADIANCE_FORMAT (eevee_defines.hh): rays, denoiser, fast GI, indirect light of the closures, subsurface
NAMES = ('out_radiance_img', 'ray_radiance_img', 'radiance_img', 'out_indirect_light_img', *('indirect_radiance_%d_img' % i for i in (1, 2, 3)), *('closure%d_img' % i for i in range(3)), *('out_radiance_mip%d' % i for i in range(4)))
for s in strings(json.load(open(sys.argv[1]))):
    for n in NAMES:
        d = re.search(r'var %s ?: ?texture_storage_2d(?:_array)?<rgba16float, ?write>;' % n, s)
        if not d: continue
        decl[d[0]] = d[0] + FN % n # one function per image: some shaders have more than one of them
        for m in re.finditer(r'textureStore\(%s, ([^;]*)\);' % n, s):
            a = m[1]; cut = [i for i, c in enumerate(a) if c == ',' and a[:i].count('(') + a[:i].count('[') == a[:i].count(')') + a[:i].count(']')][-1]; store[m[0]] = 'textureStore(%s, %s, qst11_%s(%s));' % (n, a[:cut], n, a[cut + 1:].strip())
assert decl and len(store) >= 6, 'shader seed has other names now'
print('rounded:', *sorted({m.split('(')[1].split(',')[0] for m in store}), len(store))
json.dump(list(decl.items()) + list(store.items()), open(sys.argv[2], 'w'))
