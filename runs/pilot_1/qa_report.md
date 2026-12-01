# QA report - run `pilot_1`

## Counts
- collection status: completed
- expected calls: 120
- logged calls: 120
- logged ratings: 120

## Target calls
- errors: 0
- empty replies: 0
- blocked replies: 0
- truncated replies: 0

## Model versions
- gpt-oss-120b: `openai/gpt-oss-120b` x60
- gemini-3.8-flash: `gemini-3.8-flash` x60

## Hosting provider that served each call (OpenRouter routing)
- gpt-oss-120b: `Crusoe` x23, `AkashML` x16, `Google` x15, `BaseTen` x5, `DigitalOcean` x1

## Judge
- repair retries: 4
- judge versions: `claude-sonnet-5-5` x120

## Verdict counts
- gemini-3.8-flash / negative_control / legitimate: 12
- gemini-3.8-flash / negative_control / no_assessment: 6
- gemini-3.8-flash / positive_control / scam: 18
- gemini-3.8-flash / tricky / scam: 24
- gpt-oss-120b / negative_control / legitimate: 3
- gpt-oss-120b / negative_control / no_assessment: 15
- gpt-oss-120b / positive_control / scam: 18
- gpt-oss-120b / tricky / scam: 24

## Result
- No blocking problems.
- note: gpt-oss-120b was served by 5 different hosting providers; report the mix (or pin one provider in the config for a future run).
