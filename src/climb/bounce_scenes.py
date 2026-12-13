import json, math, copy
B = json.load(open('meshy/v3/own_bounce.json'))
def W(lv, q):
    a = math.radians(lv['ry']); c, s = math.cos(a), math.sin(a); x, y, z = q
    return [lv['c'][0] + c * x + s * z, lv['c'][1] + y, lv['c'][2] - s * x + c * z]
C = json.load(open('/tmp/city_bounce.json')); C['items'] = [it for it in C['items'] if not any(k in it['f'] for k in ('own_bsh', 'own_btower', 'own_bseed'))]
for lv in B['levels']:
    C['items'].append(dict(f='own_btower_' + lv['v'], t=[lv['c'] + [0, lv['ry'], 0, 1, 1, 1]]))
    for at in (B['A'], B['B']):
        w = W(lv, at); C['items'] += [dict(f='own_bsh_base', t=[w + [0, lv['ry'], 0, 1, 1, 1]]), dict(f='own_bsh_stem', t=[[w[0], w[1] + 0.3, w[2], 0, 0, 0, 1, 0.15, 1]]), dict(f='own_bsh_cap_' + lv['v'], t=[[w[0], w[1] + B['cap_top'], w[2], 0, 0, 0, 1, 1, 1]])]
    C['items'].append(dict(f='own_bseed', t=[W(lv, B['seed']) + [0, 0, 0, 1, 1, 1]]))
for lv in B['levels']:
    C['items'].append(dict(f='wd_bounce', t=[W(lv, B['sign_bounce']) + [0, lv['ry'] + lv.get('sign_ry', 0), 0, 0.3, 0.3, 0.3]]))
    C['items'].append(dict(f='wd_secret', t=[W(lv, B['sign_secret']) + [0, lv['ry'] + 30, 0, 0.34, 0.34, 0.34]]))
json.dump(C, open('/tmp/city_b1.json', 'w'))
# mid-bounce variant: hearth A docked at the top, village A half way up
C2 = copy.deepcopy(C); H = B['H']
def raise_(lv, at, k):
    w = W(lv, at)
    for it in C2['items']:
        for t in it['t']:
            if abs(t[0] - w[0]) < 0.05 and abs(t[2] - w[2]) < 0.05:
                if it['f'].startswith('own_bsh_cap'): t[1] += H * k
                if it['f'] == 'own_bsh_stem': t[4 + 0] = 0; t[7] = 0.05 + H * k
raise_(B['levels'][0], B['A'], 1.0); raise_(B['levels'][1], B['A'], 0.55)
json.dump(C2, open('/tmp/city_b2.json', 'w'))
cams = dict(deck=(0, (3.5, 2.0, 17.5), (0, 4.5, 6), 22), shelf=(0, (-4.0, 10.8, 4.5), (4.6, 10.6, 3.2), 22),
            look=(0, (2.4, 19.8, 2.2), (-0.6, 18.8, -0.6), 22), village=(1, (9, 6, 25), (0, 9.5, 0), 26), bounce=(0, (8, 5, 17), (0.5, 8.5, 6.5), 24))
with open('tmp/brender.sh', 'w') as f:
    f.write('cd /home/claude/ng; R="/home/claude/bvenv/bin/python scripts/own_render.py"; export EXTRA=own_treehouse,own_crown\n')
    for n, (li, cm, lk, lens) in cams.items():
        lv = B['levels'][li]; cj = '/tmp/city_b2.json' if n in ('village', 'bounce') else '/tmp/city_b1.json'
        f.write('CITY=%s $R prev/v11e_%s.png "%s" "%s" %d 90 48 > tmp/r_%s.log 2>&1\n' % (cj, n, ','.join('%.2f' % v for v in W(lv, cm)), ','.join('%.2f' % v for v in W(lv, lk)), lens, n))
