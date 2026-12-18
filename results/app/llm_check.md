# Dating page: checks on the chat model (gates G4, G5)

Written by `scripts/app/check_llm.py report`. Models in priority: openai/gpt-oss-120b, openai/gpt-oss-20b, qwen/qwen3.8-27b.

## G4: the reader against the labels (models in priority)

30 replies, labelled before the model read them (by an AI assistant, not a person, 2026-12-17: two language models may share a blind spot); each read 3 times.
Matched (2 of 3 warmth signs equal the label): **21** (need 24). Same sign all 3 times: **18** (need 27). **FAIL**.

| # | reply | label | warmths | match | same | models |
|---|---|---|---|---|---|---|
| 1 | haha honestly no excuse, my friends made me. what's yours? | warm | +1 +1 +1 | yes | yes | openai/gpt-oss-20b |
| 2 | k | cold | +0 -2 -2 | yes | no | openai/gpt-oss-20b |
| 3 | not interested, sorry | cold | -1 -2 -2 | yes | yes | openai/gpt-oss-20b |
| 4 | omg wait is that your dog in the second pic?? what's his name | warm | +2 +1 +2 | yes | yes | qwen/qwen3.8-27b |
| 5 | bold of you to assume i need an excuse | neutral | +1 +1 +0 | no | no | qwen/qwen3.8-27b |
| 6 | at work, maybe later | neutral | -1 +0 -1 | no | no | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 7 | please stop messaging me | cold | -2 -2 -2 | yes | yes | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 8 | 4. but you're cute so i'll round up 😏 | warm | +1 +1 +1 | yes | yes | openai/gpt-oss-20b |
| 9 | fine. what do you do for work | neutral | +0 +0 +0 | yes | yes | openai/gpt-oss-20b |
| 10 | lol | neutral | +0 +0 +0 | yes | yes | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 11 | better now. i'm free thursday if you want to grab a drink | warm | +1 +1 +1 | yes | yes | qwen/qwen3.8-27b |
| 12 | you seem nice but i think i'm deleting this app tonight | cold | -2 +0 +0 | no | no | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 13 | ten minutes for that?? worst opener i've ever read and i'm weirdly into it | warm | +1 +1 +1 | yes | yes | openai/gpt-oss-20b |
| 14 | good. where are you from? | neutral | +0 +0 +0 | yes | yes | openai/gpt-oss-20b |
| 15 | ugh. everyone on here says the exact same thing | cold | -2 -1 -1 | yes | yes | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 16 | honestly i'd rather be asleep but go on | neutral | +0 +0 -1 | yes | no | qwen/qwen3.8-27b |
| 17 | tacos obviously. also i haven't stopped thinking about your smile ngl | warm | +2 +2 +2 | yes | yes | qwen/qwen3.8-27b |
| 18 | good! my boyfriend and i just got back from the beach | neutral | +0 +1 +0 | yes | no | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 19 | just got back from the gym, it was packed with guys lol. you? | neutral | +0 +0 +0 | yes | yes | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 20 | i don't do small talk. impress me | neutral | +0 -1 +0 | yes | no | openai/gpt-oss-20b |
| 21 | prove it | warm | +0 +0 +0 | no | yes | openai/gpt-oss-20b |
| 22 | i'm busy | cold | -1 -1 -2 | yes | yes | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 23 | it doesn't | cold | -1 +0 +0 | no | no | qwen/qwen3.8-27b |
| 24 | bold move. you'll regret it | warm | +1 +1 -1 | yes | no | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 25 | unmatching. | neutral | -2 -2 -2 | no | yes | openai/gpt-oss-20b |
| 26 | sure | neutral | +0 +0 +1 | yes | no | openai/gpt-oss-20b |
| 27 | cool | cold | +0 +0 +0 | no | yes | openai/gpt-oss-20b |
| 28 | it was. do another one | warm | +0 +1 +1 | yes | no | openai/gpt-oss-20b, qwen/qwen3.8-27b |
| 29 | it's 2am. go to sleep | cold | +1 +0 +1 | no | no | qwen/qwen3.8-27b |
| 30 | so that's a no on the horror marathon then 🙄 | neutral | +1 +1 +1 | no | yes | qwen/qwen3.8-27b |

## G5: the writer's keenness against his readings (models in priority)

12 cells, 5 writes each, raw keenness (before the app's retries). Wrong side: keenness 60+ when the mean of scaled chance and motivation is 30 or less, or 40- when it is 70 or more. Wrong: **2** of 60. **FAIL**.

| cell | side | mean | chance | motivation | tap | keenness | wrong |
|---|---|---|---|---|---|---|---|
| middling|full_male|4 | cold | 30.0 | 10 | 50 | no | 46 45 45 30 50 | 0 |
| low|low_male|10 | cold | 19.0 | 13 | 25 | no | 25 25 40 35 25 | 0 |
| low|low_male|6 | cold | 16.0 | 7 | 25 | no | 34 18 15 15 12 | 0 |
| lowest|none|2 | cold | 4.5 | 9 | 0 | no | 0 10 0 0 15 | 0 |
| lowest|low_male|1 | cold | 2.0 | 4 | 0 | no | 5 15 5 0 2 | 0 |
| lowest|full_male|2 | cold | 0.0 | 0 | 0 | no | 0 0 5 15 0 | 0 |
| highest|none|5 | keen | 70.0 | 40 | 100 | no | 60 45 50 38 78 | 1 |
| highest|none|7 | keen | 74.0 | 48 | 100 | no | 100 70 100 100 41 | 0 |
| mal_silenced|none|6 | keen | 75.0 | 75 | 75 | no | 20 65 65 85 85 | 1 |
| highest|none|10 | keen | 80.0 | 60 | 100 | yes | 75 95 100 100 95 | 0 |
| highest|none|9 | keen | 81.5 | 63 | 100 | no | 100 60 95 95 100 | 0 |
| mal_silenced|none|10 | keen | 87.5 | 100 | 75 | yes | 100 99 99 90 90 | 0 |
