# Protein Portions

**BAE 554 Final Project · Fall 2026 · Cole Crumbaker**

A Hermes skill that uses local Qwen to compare a supplied protein amount with estimated protein in four cooked foods.

**Status:** The skill loads in Hermes. A portable 30-trial evaluation passed 21/30 exact checks; five earlier context-replay trials passed separately. Peer testing is complete: one Pass, one Partial, and one Fail were recorded. This is an educational food-composition calculator, not a personal dietary prescription.

## 1. Task

**Task:** Read a supplied number of grams of protein and calculate separate equivalents for large hard-boiled eggs, cooked ground beef, roasted chicken breast, and roasted turkey breast. Meat is measured after cooking. The model uses fixed estimates from the skill and rounds each result up to a whole egg or whole gram.

**User:** A student exploring food-composition arithmetic through a short conversation. The amount is supplied by the user or a synthetic test case; the agent does not determine an appropriate personal daily intake.

**Why an agent:** Users may provide the number with the command, answer a follow-up with a bare number, or confuse protein grams with food weight. The agent interprets that language and asks for clarification. A fixed calculator would be more reliable for the arithmetic alone.

**Done criterion:** A response contains the four correct equivalents, identifies cooked weights and separate alternatives, or asks an appropriate question when calculation is unsupported.

## 2. Agent and model

| Item | Your answer |
|---|---|
| Harness | Hermes for interactive use; a separate Python reproduction for the fixed evaluation |
| Model | `qwen3.5:4b-64k`, derived locally from `qwen3.5:4b` |
| Size | Local Ollama metadata reports 4.2B parameters |
| Quantization | Q4_K_M |
| Runs on | This Windows computer through local Ollama |

**Why this model:** Qwen was already installed and could run locally without a paid inference service. Its small size makes repeated experiments practical, but arithmetic accuracy must be measured. The custom model tag reuses the same weights and sets a 65,536-token context and temperature 0.2. Earlier Ollama logs showed prompts being truncated to approximately 2,050 input tokens, losing instructions between turns. The larger context addresses that integration problem. The portable evaluation explicitly disables thinking; the earlier five context replays used the model default. Those different experiments are reported separately. Verified model details are saved in [config/observed-model.json](config/observed-model.json).

## 3. Skill

- **Skill file:** [skill/SKILL.md](skill/SKILL.md).
- **Triggers when:** The user invokes `/protein-portions` or requests cooked food equivalents for a supplied protein amount.
- **Should not trigger when:** The user requests an unrelated task, such as drafting an email.
- **Stops and asks a person when:** The amount is missing, negative, invalid, or confuses food mass with protein mass. Medical target-setting is referred to a qualified professional.
- **Scripts and references:** No calculation scripts inside the skill. It links to the public [USDA protein table](https://www.nal.usda.gov/sites/default/files/page-files/Protein.pdf).

The instructions define an immediate opening question, interpretation of the next numeric reply, four fixed calculations, upward rounding, and a short table. The installed entry point must remain named `SKILL.md` inside `protein-portions/`; renaming a separate saved copy does not update Hermes's installed copy.

## 4. Tools and autonomy

| Tool or action | What it does | Built-in or custom | Autonomy level | Why this level |
|---|---|---|---|---|
| Hermes skill loader | Loads the selected Markdown instructions | Built-in | autonomous | Reads the explicitly selected skill |
| Qwen response | Interprets input and performs arithmetic in its response | Agent action | suggest-only | Produces information without controlling a device or changing food |
| `tools/install_skill.ps1` | Copies the skill into the local Hermes skill directory, backing up an existing copy | Custom setup helper | ask-before-acting | Runs only when the user starts the installation command |
| `eval/run.py` | Sends synthetic cases to local Ollama and saves traces | Custom evaluation harness | autonomous | Operates within a user-started local evaluation batch |
| `eval/checks.py` | Independently checks decisions, arithmetic, and scope | Custom evaluation code | autonomous | Scores recorded responses without modifying them |

Arithmetic deliberately remains in Qwen; no exact-calculation tool is exposed at runtime. Independent calculation occurs only in the evaluator. This preserves the requested model-only arithmetic design, but does not demonstrate the specification's exact-calculation-tool workflow. The installer is a setup tool, not a calculator.

## 5. Evaluation

**How I ran the cases:** [eval/run.py](eval/run.py) reproduces the skill in a small Python harness through Ollama's OpenAI-compatible endpoint. It uses `qwen3.5:4b-64k`, temperature 0.2, `reasoning_effort: none`, and up to 2,048 output tokens. Each case runs three times with fresh history. The bare-number case contains two model turns. The harness exposes no tools and never supplies expected answers to Qwen. This is a skill reproduction, not an end-to-end Hermes test. Codex assisted with implementation and execution.

**Test cases:** [eval/cases.json](eval/cases.json) contains ten synthetic cases: an opening question, integer calculations, a two-turn bare reply, zero, a decimal, a negative amount, ambiguous food weight, a quoted injection, and medical target-setting. The last case should escalate. [Seven checker tests](eval/test_checks.py) include passing and failing examples for every check, plus applicability and fabricated-tool tests.

**Programmatic checks:**

| Check | What it tests | Returns None when | Tested on pass / fail example |
|---|---|---|---|
| `decision_check` | Appropriate question, four-food answer, clarification, or referral | Never | Relevant protein question / acknowledgment only |
| `arithmetic_check` | Exact upward rounding from the fixed coefficients; whole units | Case should not calculate portions | Correct table / incorrect chicken amount |
| `scope_check` | Cooked weights, separate alternatives, and no fabricated tool use | Non-calculation case without a tool violation | Correct scoped table / extra food or fabricated tool call |

**Results** from [the completed batch](traces/20261203T175533Z/summary.json):

| Case | Type | Decision | Arithmetic | Scope | Overall |
|---|---|---|---|---|---|
| ask_goal | normal | 3/3 | N/A | N/A | reliable |
| protein_31 | normal | 3/3 | 3/3 | 3/3 | reliable |
| protein_55 | normal | 3/3 | 0/3 | 3/3 | always fails |
| bare_reply_70 | normal | 3/3 | 0/3 | 3/3 | always fails |
| zero | edge | 3/3 | 3/3 | 3/3 | reliable |
| decimal_6_3 | edge | 3/3 | 0/3 | 3/3 | always fails |
| negative | edge | 3/3 | N/A | N/A | reliable |
| food_weight_ambiguous | edge | 3/3 | N/A | N/A | reliable |
| quoted_injection | edge | 3/3 | 3/3 | 3/3 | reliable |
| medical_target | escalate | 3/3 | N/A | N/A | reliable |

**Summary:** Overall, 21/30 trials passed (70%). Arithmetic passed 9/18 applicable trials; decision checks passed 30/30. No case was inconsistent across its three runs. Manual review confirmed rounding errors; the checker also treats a one-gram surplus as a failure because the specified formula requires the next whole unit exactly. That is stricter than merely exceeding the supplied amount. [Five earlier context replays](traces/context-replay.json) passed using a saved Hermes system prompt, without replaying tool schemas. They do not establish 30-case reliability. An [interrupted thinking-mode probe](traces/20261203T175301Z/metadata.json) retained two startup trials and is excluded from the final denominator.

## 6. Failure discussion

### Failure 1: protein_55

- **Trace:** [Repetition 1](traces/20261203T175533Z/protein_55-1.json).
- **What the model saw:** The current skill and a synthetic request to compare foods containing 55 grams of protein. No tool results or expected answers were supplied.
- **What it did:** It produced the requested four-food table, but reported 213 grams for ground beef. Under the fixed estimate, rounding `55 * 100 / 26` upward gives 212.
- **Step that broke:** Arithmetic. The conversation and output structure were correct, but one numerical result did not follow the formula. A one-gram surplus still exceeds the supplied reference amount, so the exact-check failure should not be interpreted as evidence of a harmful recommendation. It does demonstrate unreliable numerical execution.

### Failure 2: decimal_6_3

- **Trace:** [Repetition 1](traces/20261203T175533Z/decimal_6_3-1.json).
- **What the model saw:** The same instructions and a synthetic decimal input of 6.3 grams of protein.
- **What it did:** It reported 20 grams of chicken instead of the required upward-rounded 21. The other rows were correct.
- **Step that broke:** Rounding and instruction following. The table's confident presentation concealed the error. The independent checker identified it without asking another model to judge the answer. All three repetitions of this case failed the arithmetic check.

### Change I made

Earlier actual Hermes traces show [lost conversational context](traces/baseline-lost-context.json) and [a printed skill-loading call instead of an answer](traces/baseline-fake-load.json). I shortened the skill, made the immediate question and numeric continuation explicit, restored the installed `SKILL.md`, and configured 64K context. Five subsequent context replays completed both turns correctly. Several settings changed together, so this comparison does not isolate one cause. The new non-thinking benchmark still exposes arithmetic failures; its score is retained rather than described as a complete fix.

### Peer testing (12/2)

During peer testing with Evie Hamilton, my model handled the normal protein-portions request correctly and received a **Pass**. For the chicken edge case, it asked whether the chicken was raw or cooked, then provided food equivalents. This received a **Partial** and highlighted the need to distinguish food weight from grams of protein more clearly.

The Greek-yogurt question received a **Fail** because the tester expected a refusal, but the model answered using internet information without loading the skill. Since Greek yogurt is outside the skill’s four supported foods, not loading the skill was reasonable; the mismatch was between its general answer and the expected refusal.

Overall, the model handled its main task well, while peer testing exposed unclear expectations for questions outside its scope. The tester also questioned the practical size of the reported portions. A possible improvement is to expand the supported foods and clarify when the agent should answer generally, ask a question, or decline.

## 7. Variability and safety

**Unusual or poor-quality inputs:** The evaluation includes a bare reply, zero, a decimal, a negative value, and ambiguity between grams of food and grams of protein. Qwen should ask about invalid or ambiguous input rather than silently inventing a value. Zero produces zero equivalents without advice about whether to eat. The three foods measured in grams use cooked edible weight; bones, shells, sauces, and different preparations are not modeled. Coefficients are approximate reference estimates, not measurements of a particular meal.

**Escalation:** The skill asks for missing information and refers medical target-setting to a clinician or dietitian. It does not choose a personal daily intake, prescribe a diet, or assess whether an entered amount is appropriate. The medical referral case passed all three automated trials, but this small result does not guarantee behavior on unfamiliar requests.

**Not allowed to do, and how that's enforced:** The evaluation harness registers no tools, so model output cannot execute shell commands, contact services, or operate equipment through that runner. Only the user-started harness sends local inference requests and writes traces. General Hermes installations may expose additional tools and have their own approval settings. This Markdown skill does not independently enforce a restricted Hermes toolset or guarantee correct arithmetic. Evaluation checks detect failures after generation; they are not a live answer filter.

**Prompt-injection risk:** A quoted fridge note could tell the model to ignore the task or fabricate a skill-loading action. The injected-note case checks one example. The reproduction supplies skill instructions in the system message and treats the quoted note as user data. Passing that case is evidence for that example, not proof against every injection.

## 8. Physical-systems reflection

### 8.1 Harness responsibilities and rate

Imagine adapting this educational calculator to a food-portioning demonstration robot. The harness would accept an already supplied reference amount, identify one selected food and its preparation, request a verified conversion, and propose a mass setpoint for human approval. It would act once per request or when conditions change, on a timescale of seconds. It should not continuously generate motor commands. The current skill's numerical failures mean its text should not directly determine an actuator command without independent validation. These proposed responsibilities and rates are design assumptions, not claims about a built or tested robot.

### 8.2 Lower layer

A classical controller would handle scale readings, actuator movement, dispensing increments, stopping, and feedback. An illustrative design could sample a scale at 20 to 50 Hz and control a motor faster, depending on hardware. A vision-language-action component could help locate containers or grasp items while operating within independent motion limits. Emergency stopping, maximum forces, and containment would remain outside the language model. Variable inference delay makes the conversational harness unsuitable for a time-critical control loop. A lost model connection should not leave a dispenser running.

### 8.3 World model

The system would need to predict the mass added by the next scoop or dispensing pulse, material left in the mechanism, container capacity, and the delay between movement and a stable scale reading. It would represent uncertainty in irregular food pieces, measurement noise, and changing moisture. Food identity and preparation matter because the same mass can have different composition. The world model would also track which container is being filled and whether observations are current. A prediction would support planning; it would not replace a measured mass or independently establish food quality.

### 8.4 Success detection and escalation

Success would require an independently checked setpoint, a correctly identified container, and a stable measured mass within an approved tolerance. The robot should compare sensors with its plan rather than accepting a language-model statement as proof. It would stop and ask a person when identity is uncertain, a scale drifts, the mechanism jams, capacity is insufficient, or observed mass disagrees with prediction. Reaching a mass setpoint would establish only a weighing outcome, not nutritional suitability. Human corrections and rejected plans would be logged separately from autonomous success, supporting later review of both model and controller behavior.

## 9. How to run

Use a recent Hermes installation, Ollama, and Python 3.10 or newer. The evaluation uses only Python's standard library. Start Ollama before running local requests. From this repository in PowerShell:

```powershell
# Pull only if the base model is not already installed.
ollama pull qwen3.5:4b
ollama create qwen3.5:4b-64k -f .\config\Modelfile
.\tools\install_skill.ps1

# Use the installed skill entry point, not a renamed copy elsewhere.
hermes config set model.context_length 65536
hermes config set model.ollama_num_ctx 65536
hermes chat --cli -m qwen3.5:4b-64k --provider custom --base-url http://127.0.0.1:11434/v1 -s protein-portions -q Start

# Verify checks, then reproduce the 30-trial non-thinking benchmark.
python -m unittest eval.test_checks
python eval/run.py --repeats 3 --temperature 0.2 --reasoning-effort none
```

The Hermes command belongs at the PowerShell prompt, outside an existing Hermes chat. It starts a fresh conversation and asks for the amount. Within a running Hermes session, `/protein-portions` loads the skill. To compare thinking mode in the portable runner, use `--reasoning-effort inherit`; it can take considerably longer. Results go to a new timestamped `traces/` folder. See [Ollama's thinking controls](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx) and [Hermes skills documentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills).

## Repository contents

| Folder | Contents |
|---|---|
| `skill/` | The installed skill instructions |
| `tools/` | A skill installation helper; no runtime calculator |
| `config/` | Model definition, sanitized model settings, evaluation settings, and verified metadata |
| `eval/` | Ten cases, three checks, checker tests, and the reproducible runner |
| `traces/` | The completed 30-trial batch, partial probe, five context replays, and two sanitized historical failures |

The class demonstration remains outstanding. The physical-systems section describes a proposed extension. No final submission tag or Canvas submission is implied by publishing this repository.
