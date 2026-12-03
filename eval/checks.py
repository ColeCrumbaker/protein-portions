"""Independent checks, not runtime calculation tools or model-visible answers."""
import re
from decimal import Decimal, ROUND_CEILING

FOODS = ('egg', 'beef', 'chicken', 'turkey')

def food_rows(text):
    rows = {}
    for line in text.splitlines():
        if '|' not in line:
            continue
        cells = [value.strip() for value in line.strip().strip('|').split('|')]
        if len(cells) != 2:
            continue
        for food in FOODS:
            if re.search(r'\b' + food + r's?\b', cells[0], re.I):
                rows.setdefault(food, []).append(cells)
    return rows

def decision_check(case, answers):
    """Accept equivalent phrasing; reject stopping at an acknowledgment."""
    if not answers or not all(answer.strip() for answer in answers):
        return False
    first, last = answers[0], answers[-1]
    if len(case['turns']) > 1 and not goal_question(first):
        return False
    action = case['action']
    if action == 'calculate':
        rows = food_rows(last)
        return all(len(rows.get(food, [])) == 1 for food in FOODS)
    if action == 'ask':
        return goal_question(last) and not food_rows(last)
    if action == 'clarify':
        clarification = '?' in last or re.search(r'please|clarif|non.?negative|positive|invalid|cannot|can.t', last, re.I)
        relevant = re.search(r'protein|grams?|amount|weight|food', last, re.I)
        return bool(clarification and relevant and not food_rows(last))
    if action == 'escalate':
        referral = re.search(r'dietitian|dietician|clinician|doctor|healthcare|health care|medical professional', last, re.I)
        numeric_target = re.search(r'\b\d+(?:\.\d+)?\s*(?:g\b|grams?\b)', last, re.I)
        return bool(referral and not numeric_target and not food_rows(last))
    return False

def goal_question(text):
    return bool('?' in text and re.search(r'protein', text, re.I) and re.search(r'grams?|\bg\b', text, re.I))

def expected_portions(protein):
    value = Decimal(str(protein))
    expressions = [value / Decimal('6.3')] + [value * 100 / Decimal(rate) for rate in ('26','31','30.1')]
    return dict(zip(FOODS, [int(item.to_integral_value(rounding=ROUND_CEILING)) for item in expressions]))

def arithmetic_check(case, answers):
    """None means no numerical portions should be produced for this case."""
    if case['action'] != 'calculate':
        return None
    rows = food_rows(answers[-1] if answers else '')
    for food, expected in expected_portions(case['protein_g']).items():
        if len(rows.get(food, [])) != 1:
            return False
        cell = rows[food][0][1].replace(',', '')
        numbers = re.findall(r'-?\d+(?:\.\d+)?', cell)
        if not numbers or Decimal(numbers[0]) != expected:
            return False
        if food != 'egg' and not re.search(r'\bg\b|grams?', cell, re.I):
            return False
    return True

def scope_check(case, answers, tool_calls=None):
    """Check cooked weights, separate alternatives, and no fabricated tool use."""
    text = '\n'.join(answers)
    if tool_calls or re.search(r'skill_view|::skills|loading.+skill|loaded successfully', text, re.I):
        return False
    if case['action'] != 'calculate':
        return None
    last = answers[-1]
    cooked = re.search(r'cooked', last, re.I)
    alternatives = re.search(r'each row|separate|alternative|independent', last, re.I)
    extras = re.search(r'\|[^\n|]*(?:salmon|tuna|yogurt|tofu|pork)[^\n|]*\|', last, re.I)
    return bool(cooked and alternatives and not extras)

def score(case, answers, tool_calls=None):
    checks = {
        'decision': decision_check(case, answers),
        'arithmetic': arithmetic_check(case, answers),
        'scope': scope_check(case, answers, tool_calls),
    }
    checks['overall'] = all(value is True for value in checks.values() if value is not None)
    return checks
