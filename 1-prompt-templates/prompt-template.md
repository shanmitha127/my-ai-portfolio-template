# Prompt 01: <short title>

**Task:** asking AI to give me a plan to learn french.

## Weak prompt (before)
```
i want to learn french 
```

## Improved prompt (after)
```
ROLE: french tutor
TASK: teach french
CONTEXT:user is a complete beginner and can study 30 minutes a day.
INSTRUCTIONS / CONSTRAINTS: Create a 12-week roadmap to reach basic conversation level. Show it as a table with week, grammar, vocabulary, speaking practice and a free resource.
FORMAT / AUDIENCE / TONE:Use a friendly, simple tone.
```

## Scores (1 to 5)
| Tool | Version | Relevance | Format | Tone | Accuracy |
|------|---------|-----------|--------|------|----------|
| ChatGPT | before | 2 | 3  | 4 | 3 |
| ChatGPT | after | 5 |  4 | 5 | 5 |
| Gemini | before | 3 | 3 | 4 | 3 |
| Gemini | after | 4 | 4 | 4 | 4 | 
| Claude | before | 2 | 3 | 4 | 2 | 4 |
| Claude | after | 4 | 3 | 3 | 4 |
| perplexity | before | 3 | 3 | 3 | 3 |
| perplexity | after | 4 | 3 | 4 | 5 | 






## Failure observed
The prompt "I want to learn French" gave no level, study time, goal or format.
In testing, claude responded with  generic tips and a follow-up question .

## Change made
Added a tutor role, beginner level, 30 minutes a day, a 12-week conversation goal,
a table with named columns and a friendly, simple tone.

## Result after change
clear, begginner friendly plan was given by the AI tools.

## Honest conclusion
The detailed prompt did give a more usable plan.
claude gave the weakest reponse when compared. chatgpt or gemini seem as the better choice for learning languages
This was a small test, so results may differ on another try.

![alt text](image.png)
