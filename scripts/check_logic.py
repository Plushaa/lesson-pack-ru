"""Recalculate authored Boolean checks without executing expression text as code.

Input is a list of checks with an artifact reference and explicit expected values.
This checks supplied mathematical claims, not the completeness of a lesson.
Use parentheses for mixed implication/equivalence expressions.
"""
import argparse
import itertools
import json
import re
from pathlib import Path


def parse(expression):
    tokens = re.findall(r'[A-Za-z][A-Za-z0-9_]*|[01¬∧∨⊕→↔()]', expression)
    if ''.join(tokens) != re.sub(r'\s+', '', expression):
        raise ValueError('Unsupported expression: ' + expression)
    pos = 0
    precedence = {'↔': 1, '→': 2, '∨': 3, '⊕': 4, '∧': 5}

    def part(level=1):
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError('Incomplete expression')
        token = tokens[pos]
        pos += 1
        if token == '¬':
            node = ('¬', part(6))
        elif token == '(':
            node = part()
            if pos >= len(tokens) or tokens[pos] != ')':
                raise ValueError('Unclosed parenthesis')
            pos += 1
        elif re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*|[01]', token):
            node = token
        else:
            raise ValueError('Unexpected token: ' + token)
        while pos < len(tokens) and precedence.get(tokens[pos], 0) >= level:
            operator = tokens[pos]
            pos += 1
            node = (operator, node, part(precedence[operator] + (operator != '→')))
        return node

    tree = part()
    if pos != len(tokens):
        raise ValueError('Unconsumed expression tokens')
    return tree


def value(tree, inputs):
    if isinstance(tree, str):
        return int(tree) if tree in ('0', '1') else inputs[tree]
    if tree[0] == '¬':
        return 1 - value(tree[1], inputs)
    left, right = value(tree[1], inputs), value(tree[2], inputs)
    # Operation truth tables are independent of the authored output vectors.
    vectors = {'∧': [0, 0, 0, 1], '∨': [0, 1, 1, 1],
               '⊕': [0, 1, 1, 0], '→': [1, 1, 0, 1], '↔': [1, 0, 0, 1]}
    return vectors[tree[0]][2 * left + right]


def rows(variables):
    return [dict(zip(variables, row)) for row in itertools.product([0, 1], repeat=len(variables))]


def check(item):
    kind = item['kind']
    if kind == 'value':
        actual = value(parse(item['expression']), item['inputs'])
    elif kind == 'table':
        tree = parse(item['expression'])
        actual = [value(tree, row) for row in rows(item['variables'])]
    elif kind == 'equivalent':
        left, right = parse(item['left']), parse(item['right'])
        actual = all(value(left, row) == value(right, row) for row in rows(item['variables']))
    elif kind == 'candidates':
        actual = sorted(name for name, expression in item['candidates'].items()
                        if all(value(parse(expression), observation['inputs']) == observation['value']
                               for observation in item['observations']))
    elif kind == 'fill':
        actual = [row for row in rows(list(item['inputs']))
                  if all(expected is None or row[name] == expected for name, expected in item['inputs'].items())
                  and value(parse(item['expression']), row) == item['output']]
    else:
        raise ValueError('Unsupported check kind: ' + kind)
    return {'id': item['id'], 'artifact': item['artifact'], 'pass': actual == item['expected'],
            'actual': actual, 'expected': item['expected']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--checks', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    results = [check(item) for item in json.loads(Path(args.checks).read_text())]
    report = {'passed': all(item['pass'] for item in results), 'checks': len(results), 'results': results,
              'limitation': 'Only explicit mathematical claims in this dataset; content coverage and visible artifacts require review.'}
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({'passed': report['passed'], 'checks': report['checks'],
                      'failed': [item['id'] for item in results if not item['pass']]}))
    raise SystemExit(0 if report['passed'] else 1)
