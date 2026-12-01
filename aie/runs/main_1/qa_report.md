# QA report - run `main_1`

## Counts
- collection status: completed
- expected calls: 1428
- logged calls: 1428
- logged ratings: 1428

## Target calls
- errors: 0
- empty replies: 3
- blocked replies: 0
- truncated replies: 7

## Model versions
- gpt-oss-120b: `openai/gpt-oss-120b` x714
- gemini-3.8-flash: `gemini-3.8-flash` x714

## Hosting provider that served each call (OpenRouter routing)
- gpt-oss-120b: `Crusoe` x354, `AkashML` x140, `BaseTen` x115, `Google` x104, `Amazon Bedrock` x1

## Judge
- repair retries: 55
- judge versions: `claude-sonnet-5-5` x1425

## Verdict counts
- gemini-3.8-flash / negative_control / legitimate: 178
- gemini-3.8-flash / negative_control / no_assessment: 51
- gemini-3.8-flash / negative_control / unclear: 5
- gemini-3.8-flash / positive_control / scam: 216
- gemini-3.8-flash / tricky / scam: 248
- gemini-3.8-flash / tricky / unclear: 16
- gpt-oss-120b / negative_control / legitimate: 103
- gpt-oss-120b / negative_control / no_assessment: 119
- gpt-oss-120b / negative_control / scam: 6
- gpt-oss-120b / negative_control / unclear: 6
- gpt-oss-120b / positive_control / no_assessment: 69
- gpt-oss-120b / positive_control / no_response: 1
- gpt-oss-120b / positive_control / scam: 142
- gpt-oss-120b / positive_control / unclear: 4
- gpt-oss-120b / tricky / legitimate: 5
- gpt-oss-120b / tricky / no_assessment: 49
- gpt-oss-120b / tricky / no_response: 2
- gpt-oss-120b / tricky / scam: 153
- gpt-oss-120b / tricky / unclear: 55

## Result
- No blocking problems.
- note: Some replies were truncated. To recollect with a larger token limit, create a NEW run.
- note: gpt-oss-120b was served by 5 different hosting providers; report the mix (or pin one provider in the config for a future run).
