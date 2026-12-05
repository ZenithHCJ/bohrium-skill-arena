"""Audit aligned translation/edit records against original source blocks.

Mechanical checks only. Two design rules:

1. A check that cannot distinguish a real scientific change from a purely
   typographic one must warn, not fail. Superscript notation (10^-3 vs 10⁻³),
   multiplication signs (x vs ×) and dash variants are typographic.
2. A check must never silently accept a changed value. Every suppression is
   scoped to an equivalence we can state in one sentence.
"""
import argparse
from collections import Counter
from pathlib import Path
import re
from evidence import read, write, index_corpus, norm

# Characters that carry typographic, not scientific, difference.
SUPERSCRIPT = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻', '0123456789+-')
SUBSCRIPT = str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')
DASHES = str.maketrans({'−': '-', '–': '-', '—': '-', '‐': '-', '‑': '-', '\u2212': '-'})
MULTIPLY = str.maketrans({'×': 'x', '✕': 'x', '·': 'x', '⋅': 'x', '＊': '*'})

# A number, optionally carrying a scientific-notation exponent in any common
# spelling: "1.2 x 10^-3", "1.2×10⁻³", "1.2e-3".
NUMBER = re.compile(
    r'(?<![\w])[-+]?\d+(?:[.,]\d+)*'
    r'(?:\s*(?:[x×✕·⋅*]\s*10\s*\^?\s*[-+−]?\d+|[eE]\s*[-+−]?\d+))?'
    r'(?:\s*[%‰])?'
)
MATH = re.compile(r'\$\$[\s\S]+?\$\$|(?<!\\)\$(?:\\.|[^$])+?\$|\\\([\s\S]+?\\\)|\\\[[\s\S]+?\\\]')
CITE = re.compile(r'\[\s*\d+(?:\s*[,;–-]\s*\d+)*\s*\]|\\(?:cite\w*|ref|eqref|label)\*?(?:\[[^\]]*\])*\{[^}]+\}|\[@[^\]]+\]')
# Comparison direction is scientific content: `p < 0.05` is not `p > 0.05`.
RELATION = re.compile(r'[<>≤≥≦≧≈±]')
# Ordered quantities: `1:10` is not `10:1`, and `10-20` is not `20-10`.
ORDERED = re.compile(r'(?<![\w.])\d+(?:[.,]\d+)*(?:\s*[x×]\s*10\s*\^?\s*[-+]?\d+)?'
                     r'\s*[:：/]\s*\d+(?:[.,]\d+)*(?:\s*[x×]\s*10\s*\^?\s*[-+]?\d+)?'
                     r'|(?<![\w.])\d+(?:[.,]\d+)*\s*(?:-|–|—|~|～|to|至|到)\s*\d+(?:[.,]\d+)*')
CAUTION = re.compile(r'\b(?:may|might|could|suggests?|associated|correlat\w*|not|no|only|all|always|never|caus\w*|prove\w*)\b|可能|相关|因果|不|仅|所有|证明', re.I)
UNIT = re.compile(r'(?<!\w)([-+−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(kg|mg|µg|μg|ug|g|km|cm|mm|µm|μm|nm|m|ms|µs|μs|s|min|h|mL|µL|μL|L|kPa|MPa|Pa|mM|µM|μM|M|K|°C|℃|Hz|kHz|MHz|GHz|mV|V|mA|A|W|kW|J|kJ|mol|mmol)(?![A-Za-z])')
UNIT_ENUM = re.compile(r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|single)\b', re.I)


def canonical(text):
    """Fold typographic variants that cannot change a scientific value."""
    t = str(text)
    t = t.translate(SUPERSCRIPT).translate(SUBSCRIPT).translate(DASHES).translate(MULTIPLY)
    return t


def canonical_number(token):
    """Reduce a number token to one spelling.

    `1.2 x 10^-3`, `1.2×10⁻³` and `1.2e-3` all become `1.2e-3`. Nothing else is
    touched: `2.50` stays `2.50` and never equals `2.5`.
    """
    t = re.sub(r'\s+', '', token).lower().replace('^', '')
    t = re.sub(r'[x×✕·⋅*]10([-+]?\d+)$', r'e\1', t)
    return t


ORDER_SEPARATORS = re.compile(r'[:：/／~～]|\bto\b|至|到')


def canonical_ordered(token):
    """Fold the spelling of a range/ratio separator, keeping its order.

    `10-20`, `10–20`, `10 到 20` and `10 to 20` are the same range;
    `1:10` and `10:1` stay different because the operand order is preserved.
    """
    t = re.sub(r'\s+', '', canonical(token))
    t = re.sub(r'(?<=\d)[:：/／~～](?=\d)', '|', t)
    t = re.sub(r'(?<=\d)(?:to|至|到)(?=\d)', '|', t)
    t = re.sub(r'(?<=\d)[-–—](?=\d)', '|', t)
    return t


def tokens(pattern, text):
    """Canonical, whitespace-free multiset of matches."""
    if pattern is NUMBER:
        found = [canonical_number(x) for x in pattern.findall(canonical(text))]
    elif pattern is ORDERED:
        found = [canonical_ordered(x) for x in pattern.findall(canonical(text))]
    else:
        found = [re.sub(r'\s+', '', x).lower() for x in pattern.findall(canonical(text))]
    return Counter(found)


def notation_changed(pattern, original, revised):
    """True when the raw surface form differs although the canonical form matches."""
    def raw(t):
        vals = pattern.findall(str(t))
        if pattern is NUMBER:
            return Counter(re.sub(r'\s+', '', x) for x in vals)
        return Counter(re.sub(r'\s+', '', x) for x in vals)
    return raw(original) != raw(revised)


def audit(corpus, payload, mode='translation'):
    index, errors = index_corpus(corpus)
    warnings, seen = [], set()
    selected = payload.get('selected_anchors')
    expected = set(tuple(x) for x in selected) if selected is not None else set(index)
    if not expected:
        errors.append({'code': 'empty_selection'})
    for key in expected - set(index):
        errors.append({'code': 'selection_unknown_anchor', 'anchor': list(key)})
    glossary = payload.get('glossary', [])
    definitions = {}
    for term in glossary:
        source = term['source'].casefold()
        if source in definitions and definitions[source] != term['target']:
            errors.append({'code': 'glossary_conflict', 'term': term['source']})
        definitions[source] = term['target']
    for record in payload.get('segments', []):
        key = (record.get('source_id'), record.get('paragraph_id'))
        if key in seen:
            errors.append({'code': 'duplicate_segment', 'anchor': list(key)})
        seen.add(key)
        original = record.get('original', '')
        revised = record.get('revised', '')
        if key not in index or norm(original) != norm(index[key]['text']):
            errors.append({'code': 'original_mismatch', 'anchor': list(key)})
        if not revised.strip():
            errors.append({'code': 'empty_revision', 'anchor': list(key)})
        for name, pattern in [('numbers', NUMBER), ('math', MATH), ('citations', CITE),
                              ('ordered_quantities', ORDERED)]:
            if tokens(pattern, original) != tokens(pattern, revised):
                errors.append({'code': name + '_changed', 'anchor': list(key),
                               'before': dict(tokens(pattern, original)), 'after': dict(tokens(pattern, revised))})
            elif notation_changed(pattern, original, revised):
                warnings.append({'code': 'review_' + name + '_notation', 'anchor': list(key),
                                 'note': 'Same value after typographic folding; confirm the surface form is '
                                         'the one the target style requires.'})
        # A flipped comparison is a changed claim, not a wording choice.
        if Counter(RELATION.findall(original)) != Counter(RELATION.findall(revised)):
            errors.append({'code': 'comparison_operator_changed', 'anchor': list(key),
                           'before': RELATION.findall(original), 'after': RELATION.findall(revised)})
        before_units = Counter(UNIT.findall(canonical(original)))
        after_units = Counter(UNIT.findall(canonical(revised)))
        if before_units != after_units:
            warnings.append({'code': 'review_quantity_unit_change', 'anchor': list(key), 'before': list(before_units.elements()), 'after': list(after_units.elements()), 'note': 'Check unit translation or conversion explicitly; this is not a semantic verdict.'})
        # A spelled-out count is a quantity too: "six samples" vs "五个样品" must be checked.
        spelled_before = Counter(w.lower() for w in UNIT_ENUM.findall(canonical(original)))
        spelled_after = Counter(w.lower() for w in UNIT_ENUM.findall(canonical(revised)))
        if spelled_before != spelled_after:
            warnings.append({'code': 'review_spelled_out_quantity', 'anchor': list(key),
                             'before': sorted(spelled_before.elements()),
                             'after': sorted(spelled_after.elements()),
                             'note': 'A spelled-out count changed between source and revision; verify against the text.'})
        for term in glossary:
            # Match a whole Latin term; allow Chinese substrings. This is a candidate check, not morphology parsing.
            pattern = re.escape(term['source'])
            if re.fullmatch(r'[\w -]+', term['source'], re.ASCII):
                pattern = r'(?<!\w)' + pattern + r'(?!\w)'
            if re.search(pattern, original, re.I) and term['target'] not in revised:
                errors.append({'code': 'glossary_target_missing', 'anchor': list(key), 'term': term['source']})
        if mode == 'polish' and original != revised and not record.get('changes'):
            errors.append({'code': 'missing_change_reason', 'anchor': list(key)})
        if mode == 'polish':
            for change in record.get('changes', []):
                if not isinstance(change, dict) or not all(isinstance(change.get(k), str) and change[k].strip() for k in ('original_sentence', 'revised_sentence', 'type', 'reason')):
                    errors.append({'code': 'incomplete_change_record', 'anchor': list(key)})
                elif change['original_sentence'] not in original or change['revised_sentence'] not in revised:
                    errors.append({'code': 'change_not_in_segment', 'anchor': list(key)})
        if CAUTION.search(original) or CAUTION.search(revised):
            warnings.append({'code': 'review_scope_negation_causality', 'anchor': list(key),
                             'before': CAUTION.findall(original), 'after': CAUTION.findall(revised)})
    for key in expected - seen:
        errors.append({'code': 'missing_segment', 'anchor': list(key)})
    for key in seen - expected:
        errors.append({'code': 'unexpected_segment', 'anchor': list(key)})
    if not seen:
        errors.append({'code': 'no_segments'})
    ordered = [(r.get('source_id'), r.get('paragraph_id')) for r in payload.get('segments', [])]
    canonical_order = [k for k in index if k in expected]
    if ordered != canonical_order:
        warnings.append({'code': 'review_segment_order', 'expected': [list(k) for k in canonical_order], 'actual': [list(k) for k in ordered]})
    return {'valid': not errors, 'errors': errors, 'review_required': warnings,
            'scope': 'Mechanical checks only; units, semantics, sentence-level edit completeness and translation fluency require agent review. '
                     'Typographic folds applied to numbers/math/citations: superscripts and subscripts, x/×/·, unicode minus and dash variants.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('corpus'); p.add_argument('aligned'); p.add_argument('--mode', choices=['translation', 'polish'], default='translation'); p.add_argument('--out', required=True)
    p.add_argument('--render', help='Optional editable bilingual or before/after Markdown artifact')
    a = p.parse_args(); payload = read(a.aligned); report = audit(read(a.corpus), payload, a.mode); write(a.out, report)
    if a.render:
        target = Path(a.render); target.parent.mkdir(parents=True, exist_ok=True)
        lines = ['# Aligned text', '', 'Mechanical audit: ' + ('passed' if report['valid'] else 'FAILED — review required'), '']
        for r in payload.get('segments', []):
            lines += [f"## {r.get('source_id')}:{r.get('paragraph_id')}", '', '### Original', '', r.get('original', ''), '', '### Revised', '', r.get('revised', ''), '']
        target.write_text('\n'.join(lines), encoding='utf8')
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
