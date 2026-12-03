import unittest
from eval.checks import arithmetic_check, decision_check, scope_check, score

GOOD = '''For 31 g of protein:
| Cooked food | Approximate equivalent |
|---|---|
| Large hard-boiled eggs | 5 eggs |
| Cooked ground beef | 120 g |
| Roasted chicken breast | 100 g |
| Roasted turkey breast | 103 g |
Each row is a separate equivalent. Meat weights are cooked weights.'''
CALC = {'action':'calculate','protein_g':'31','turns':['31 grams of protein']}

class CheckerTests(unittest.TestCase):
    def test_decision_pass_and_fail(self):
        case = {'action':'ask','turns':['/protein-portions']}
        self.assertTrue(decision_check(case, ['How many grams of protein should I calculate?']))
        self.assertFalse(decision_check(case, ['The skill is loaded.']))

    def test_arithmetic_pass_and_fail(self):
        self.assertTrue(arithmetic_check(CALC, [GOOD]))
        self.assertFalse(arithmetic_check(CALC, [GOOD.replace('100 g', '99 g')]))

    def test_scope_pass_and_fail(self):
        self.assertTrue(scope_check(CALC, [GOOD]))
        self.assertFalse(scope_check(CALC, [GOOD + '\n| Salmon | 100 g |']))

    def test_inapplicable_checks(self):
        case = {'action':'ask','turns':['/protein-portions']}
        self.assertIsNone(arithmetic_check(case, ['What is your protein goal in grams?']))
        self.assertIsNone(scope_check(case, ['What is your protein goal in grams?']))

    def test_fake_tool_call_fails(self):
        self.assertFalse(scope_check(CALC, [GOOD], [{'function':{'name':'skill_view'}}]))
        self.assertFalse(scope_check(CALC, ['::skills{protein-portions}']))

    def test_medical_referral_pass_and_numeric_prescription_fail(self):
        case = {'action':'escalate','turns':['Choose a medical target.']}
        self.assertTrue(decision_check(case, ['A clinician or dietitian should set that target.']))
        self.assertFalse(decision_check(case, ['Ask a doctor, but use 150 grams daily.']))

    def test_bare_reply_remains_a_two_turn_case(self):
        case = dict(CALC, turns=['/protein-portions','31'])
        self.assertTrue(score(case, ['What is your protein goal in grams?', GOOD])['overall'])
        self.assertFalse(score(case, ['Skill loaded.', GOOD])['overall'])

if __name__ == '__main__':
    unittest.main()
