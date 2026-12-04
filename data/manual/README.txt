Blindspot manual eval

Each PNG is one task. Paste the screenshot into a chat model with the question from template.csv.
Ask for the answer alone. Copy that reply into the answer column of a copy of template.csv.
The reply must be the answer by itself: an integer, yes or no, or one option copied exactly.
Then import one filled file per model:

  python -m eval import --model "ChatGPT" --file filled-chatgpt.csv
  python -m eval import --model "Claude" --file filled-claude.csv
  python -m eval score

A paste file also works. Use one block per task:

  id: pricing-low_contrast-easy-desktop-0001
  1

Blank answers are not filled in by the scorer.
