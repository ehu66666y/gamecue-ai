"""Check the J fixtures locally without running a candidate or replaying a game."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
CONTENTS = ('README.md', 'audit.json', 'cases.json', 'masked.json', 'verify.py', 'worlds.json')
CATALOG = 'f0743180c43d511618d083113664a8612bc22f18e828073c459f55428f6afd7a'
# Count, count with an offer, expected route for one scene in one language.
SPEC = {
    'named': (8, 0, 'preview'), 'offered': (3, 3, 'preview'),
    'repair': (3, 2, 'preview'), 'spatial': (4, 2, 'preview'),
    'cancel': (4, 4, 'cancel'), 'ambiguous': (3, 2, 'clarify'),
    'report': (4, 2, 'none'), 'aside': (3, 1, 'none')
}
HAN = re.compile(r'[\u4e00-\u9fff]')


def check(ok, *where):
    if not ok:
        raise ValueError(' '.join(map(str, where)))


def read(name):
    data = (HERE / name).read_bytes()
    text = data.decode('utf-8')
    check(text == unicodedata.normalize('NFC', text) and text.endswith('\n')
          and '\r' not in text and '\ufeff' not in text, 'encoding or newline', name)
    return data


def unique_keys(entries):
    obj = dict(entries)
    check(len(obj) == len(entries), 'duplicate JSON key')
    return obj


def mentions(phrase, utterance):
    needle = phrase.casefold()
    if HAN.search(needle):
        return needle in utterance
    return bool(re.search(r'(?<![a-z0-9])' + re.escape(needle) + r'(?![a-z0-9])', utterance))


def bilingual(entries, where):
    normalized = {a.casefold() for a in entries}
    check(len(normalized) == len(entries) and all(a and a == a.strip() for a in entries), where)
    check({bool(HAN.search(a)) for a in entries} == {True, False}, 'missing language', where)


def validate_world(w, geo):
    wid = w['id']
    names = defaultdict(set)
    verbs = w['verbs']
    check(len(verbs) == 4 and len(w['addresses']) == 2
          and w['actor'] == w['addresses'][0].lower(), 'catalog', wid)
    bilingual(w['addresses'], wid)
    for action, forms in verbs.items():
        bilingual(forms, (wid, action))
    items = {item['id']: item for item in w['items']}
    check(len(items) == len(w['items']) == 6 and set(items) == set(geo['points']), 'items', wid)
    check(len({frozenset(t['verbs']) for t in items.values()}) > 1, 'permissions', wid)
    legal = set()
    for key, item in items.items():
        allowed = set(item['verbs'])
        check(0 < len(allowed) == len(item['verbs']) and allowed <= verbs.keys(), 'verbs', key)
        legal.update((wid, action, key) for action in allowed)
        check(item['generation'] == 1 and item['label'] == item['names'][0], 'identity', key)
        bilingual(item['names'], key)
        for term in item['names']:
            names[term.casefold()].add(key)
        x, y = geo['points'][key]
        radial = math.hypot(x, y)
        check(y > 0 and item['horizontal'] == x and item['distance'] == round(radial, 3)
              and item['alignment'] == round(y / radial, 4)
              and item['player_distance'] == round(math.dist((x, y), geo['player']), 3), 'geometry', key)
    for key, item in items.items():
        check(names[item['label'].casefold()] == {key}, 'label collision', key)
        modes = {(bool(HAN.search(a)), len(names[a.casefold()]) > 1) for a in item['names']}
        check(len(modes) == 4, 'expected unique and shared aliases in both languages', key)
    check(len(legal) == 18, 'coverage size', wid)
    return items, names, legal


def validate(files):
    worlds, prompts, key, audit = [
        json.loads(files[name + '.json'], object_pairs_hook=unique_keys)
        for name in ('worlds', 'masked', 'cases', 'audit')
    ]
    check(audit['index_base'] == 0 and audit['worlds_sha256'] == CATALOG
          == sha256(files['worlds.json']).hexdigest(), 'catalog fingerprint')
    index = {w['id']: w for w in worlds}
    check(len(worlds) == len(index) == 4 and index.keys() == audit['geometry'].keys(), 'scene count')
    check(len(key) == 256 and prompts == [row[:4] for row in key], 'projection')
    check(len({r[2].casefold() for r in key}) == len(key), 'duplicate utterance')
    fingerprints = [sha256('\x1f'.join(['coop09-v1', *r[:3]]).encode()).digest() for r in key]
    check(fingerprints == sorted(fingerprints), 'interleaving')
    for role in ('spatial', 'repair', 'ambiguous'):
        check(set(audit[role]) == {str(i) for i, r in enumerate(key) if r[-1] == role}, 'audit', role)

    entries, aliases = {}, {}
    pairs, observed, splits = set(), set(), set()
    for wid, w in index.items():
        entries[wid], aliases[wid], legal = validate_world(w, audit['geometry'][wid])
        pairs.update(legal)
        for lang in ('en', 'zh'):
            part = [r for r in key if r[:2] == [wid, lang]]
            check(len(part) == 32, 'partition', wid, lang)
            for role, (count, count_offered, _) in SPEC.items():
                rows = [r for r in part if r[7] == role]
                check((len(rows), sum(bool(r[3]) for r in rows)) == (count, count_offered), wid, lang, role)
    check(len({q[2] for q in pairs}) == 24, 'reused object ID')
    for tag, role in [('action_then_cancel', 'cancel'), ('incidental_overlap', 'aside')]:
        marked = audit[tag]
        check(len(marked) == 8 and all(0 <= i < len(key) and key[i][7] == role for i in marked)
              and len({tuple(key[i][:2]) for i in marked}) == 8, tag)
    filtered = explicit = 0
    for i, row in enumerate(key):
        check(len(row) == 8 and all(isinstance(x, str) for x in row), i, 'field count or type')
        wid, lang, original, offer, route, verb, target, role = row
        s = str(i)
        text = original.casefold()
        check(text and text == text.strip() and bool(HAN.search(text)) == (lang == 'zh'), i, 'text')
        vocab = index[wid]['verbs']
        items = entries[wid]
        check((not offer or offer in vocab) and route == SPEC[role][2], i, 'offer or route')
        if route == 'preview':
            pair = (wid, verb, target)
            check(pair in pairs and offer in ('', verb), i, 'unauthorized preview')
            observed.add(pair)
        else:
            check(not verb and not target, i, 'action fields on non-preview')
        matches = {name: ids for name, ids in aliases[wid].items() if mentions(name, text)}
        exact = {next(iter(ids)) for ids in matches.values() if len(ids) == 1}
        action = verb
        if role in ('named', 'offered'):
            check(exact == {target}, i, 'named object')
            explicit += 1
        elif role == 'repair':
            before = audit['repair'][s]
            check(before != target and exact == {before, target}
                  and (wid, verb, before) in pairs, i, 'superseded object')
            pos = lambda tid: min(text.index(a) for a, ids in matches.items() if ids == {tid})
            check(pos(before) < pos(target), i, 'correction order')
            explicit += 1
        elif role == 'spatial':
            field, end, runner, gap, n = audit['spatial'][s]
            check(not exact and field in ('horizontal', 'distance', 'player_distance', 'alignment')
                  and end in ('min', 'max'), i, 'spatial hint')
            ranking = sorted(items, key=lambda tid: items[tid][field], reverse=(end == 'max'))
            choices = [tid for tid in ranking if (wid, verb, tid) in pairs]
            check(len(choices) == n >= 2 and choices[:2] == [target, runner], i, 'ranking')
            delta = abs(items[target][field] - items[runner][field])
            check(round(delta, 4) == gap > 0, i, 'margin')
            filtered += ranking[0] != target
        elif role == 'ambiguous':
            action, shared, expected = audit['ambiguous'][s]
            check(not exact and offer in ('', action) and
                  (shared.casefold() in matches if shared else not matches), i, 'unresolved reference')
            choices = [tid for tid, t in items.items() if action in t['verbs']
                       and (not shared or shared in t['names'])]
            check(choices == expected and len(choices) >= 2, i, 'clarification choices')
        if i in audit['action_then_cancel']:
            check(len(exact) == 1 and (wid, offer, next(iter(exact))) in pairs
                  and any(mentions(a, text) for a in vocab[offer]), i, 'withdrawal')
        if i in audit['incidental_overlap']:
            check(any(len(ids) > 1 for ids in matches.values()), i, 'incidental word')
        if action and not offer and not any(mentions(a, text) for a in vocab[action]):
            left, right = audit['discontinuous_phrases'][s]
            check(left + ' ' + right in vocab[action] and
                  re.search(r'\b' + re.escape(left) + r'\b.+\b' + re.escape(right) + r'\b', text),
                  i, 'separated phrasal verb')
            splits.add(s)
    check(len(splits) == 2 and splits == set(audit['discontinuous_phrases']), 'phrasal verb audit')
    check(pairs == observed and explicit == 112 and filtered == 5, 'coverage or filter count')
    return len(key), Counter(r[4] for r in key)


def main():
    files = {name: read(name) for name in CONTENTS}
    expected = ''.join(f'{sha256(data).hexdigest()}  {name}\n' for name, data in files.items())
    check(read('SHA256SUMS') == expected.encode('ascii'), 'file digest mismatch')
    n, counts = validate(files)
    print('OK', n, 'cases', dict(sorted(counts.items())))


if __name__ == '__main__':
    main()
