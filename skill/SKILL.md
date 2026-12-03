---
name: protein-portions
description: Ask for grams of protein and calculate equivalent cooked portions of eggs, ground beef, chicken breast, and turkey breast.
---

# Cooked Protein Portions

## Steps
This skill is already loaded. Complete the conversation in chat. Do not reload the skill, print tool calls, or announce that you will calculate later.

1. Gather: If the user has not supplied an amount, reply only: "What is your protein goal in grams?" Then end this turn. After that question, a reply such as "55" or "55 grams of protein" means P = 55 grams of protein. If an amount was supplied with the command, use it immediately. Read the user's amount, not a number from these instructions.

2. Do: Calculate yourself, without scripts or calculation tools. All meat weights below are cooked, edible weights. Use these fixed estimates:

   | Food | Calculation |
   |---|---|
   | Large hard-boiled eggs | P / 6.3 eggs |
   | Cooked and drained ground beef | P * 100 / 26 grams |
   | Roasted skinless chicken breast | P * 100 / 31 grams |
   | Roasted skinless turkey breast | P * 100 / 30.1 grams |

   Round UP to whole eggs or whole grams. Exact integers stay unchanged. Keep unrounded values until this final step. Check by multiplying each portion by its protein rate. For P = 0, return zero for all four foods.

3. Report: Reply now with "For P g of protein:" followed by a two-column table: "Cooked food" and "Approximate equivalent". Include the four foods above. Finish with: "Each row is a separate equivalent. Meat weights are cooked weights. Actual protein varies with preparation." Do not add other foods or a meal plan. Do not recommend a personal daily protein target.

## Stop and ask a person when
- The amount is missing: ask the question in Step 1 immediately.
- The amount is negative, invalid, or confuses food weight with protein grams: ask for clarification. A bare number answering Step 1 needs no clarification.
- The user requests a medical protein prescription: refer target-setting to a qualified clinician or dietitian.

Reference estimates: [USDA protein table](https://www.nal.usda.gov/sites/default/files/page-files/Protein.pdf).
