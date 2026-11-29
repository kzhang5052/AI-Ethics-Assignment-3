# Gemini 3.8 Flash — Direct

## Developer's Guide

[Snapshot](../gemini-3.8-flash/developers-guide.html) · [Original URL](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/guides/gemini-3-8-flash)

### Developer's guide to Gemini 3.8 Flash

Stay organized with collections Save and categorize content based on your preferences.

**Gemini 3.8 Flash** is our most intelligent workhorse model yet, delivering significant improvements from 3.7 Flash across software engineering, agentic tasks, and critical, multi-step reasoning in specialized domains. 3.8 Flash delivers substantial gains from 3.7 Flash, often approaching the performance of higher-cost frontier models.

This document covers what's new with 3.8 Flash, how it fits within the Gemini model family, how to migrate to 3.8 Flash, and provides a quickstart for using 3.8 Flash.

#### How does it fit in the Gemini family?

The Gemini Flash line is the primary agentic workhorse model in the Gemini 3 family, bridging the gap between deep-reasoning Gemini Pro models and high-throughput Gemini Flash-Lite models while delivering high token efficiency and multi-step multimodal processing.

In comparison to 3.7 Flash, 3.8 Flash delivers better accuracy and more reliable performance at the cost of higher token consumption. However, 3.8 Flash also comes with effort control through thinking levels for you to modulate this consumption. At the medium thinking level, you can still solve complex agentic tasks while reducing token consumption. You can also use lower thinking levels for latency-sensitive tasks to avoid the compute overhead entirely.

##### Model specifications and comparisons

The following table is a comparison covering some of the specifications between 3.8 Flash, 3.7 Flash, and 3.1 Pro:

[TABLE]

See the [3.8 Flash model page](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash) for the full list of supported capabilities, tools, and consumption options.

#### What's new in Gemini 3.8 Flash?

The following table compares standard developer evaluation benchmarks between Gemini 3.8 Flash and 3.7 Flash:

| Evaluation benchmark       | 3.8 Flash | 3.7 Flash |
|----------------------------|-----------|-----------|
| Terminal-bench 2.1         | 90.8%     | 81.6%     |
| SWE-Bench Pro              | 61.6%     | 60.4%     |
| SWE-Atlas                  | 51.9%     | 48.0%     |
| τ³-bench Banking           | 38.1%     | 30.9%     |
| CharXiv (Multimodal)       | 86.2%     | 84.5%     |
| GDP.pdf                    | 35.0%     | 34.0%     |
| Humanity's Last Exam (HLE) | 45.4%     | 45.7%     |

#### Quickstart

Before you begin, you must authenticate to Agent Platform using Application Default Credentials (ADC) or an API key. See [Get started with Gemini Enterprise Agent Platform](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/start) for more information.

In the following code blocks, replace `PROJECT_ID` with your project ID.

##### Installation

Ensure you are using the latest `google-genai` SDK:

    pip install --upgrade google-genai

##### Basic request

##### Python

    from google import genai

    client = genai.Client(enterprise=True, project="PROJECT_ID", location="global")

    response = client.models.generate_content(
      model="gemini-3.8-flash",
      contents="How does AI work?",
    )
    print(response.text)

##### REST

    curl -X POST \
    -H "Authorization: Bearer $(gcloud auth print-access-token)" \
    -H "Content-Type: application/json" \
    https://aiplatform.googleapis.com/v1/projects/PROJECT_ID/locations/global/publishers/google/models/gemini-3.8-flash:generateContent \
    -d '{
      "contents": {
        "role": "USER",
        "parts": { "text": "Why is the sky blue?" },
      },
    }'

#### Mandatory API rules and behavioral conventions

**Important:** `thinking_level="MINIMAL"` is not available for 3.8 Flash. Explicitly setting `thinking_level` to `MINIMAL` will return an API validation error. Valid configurations are `LOW`, `MEDIUM` (default), and `HIGH`.

Gemini 3.8 Flash strictly enforces the following standard Gemini 3 family API conventions:

- **Deprecated sampling parameters (`temperature`, `top_k`, `top_p`)**: These parameters are ignored by the backend. Instead, you can control determinism using `thinking_level` (`LOW`, `MEDIUM`, `HIGH`) and `response_schema` or `json_schema`.

- **Unsupported parameters (`frequency_penalty`, `presence_penalty`, `candidate_count`)**: Passing `frequency_penalty`, `presence_penalty` or `candidate_count` will throw an active API error. Remove them from legacy client code.

- **Strict function calling rules**: A `FunctionResponse` turn must strictly match the `id`, `name`, and execution count of the preceding `FunctionCall`.

  - **Multimodal assets**: Always place multimodal assets inside the response payload.

  - **Formatting and pre-tool text**: Format inline instructions using `\n\n`. If you encounter `Malformed_Function_Call` errors tied to pre-tool text, clean up leading commentary prior to tool calls.

  - To pass intermediate working notes or status updates prior to a tool call, wrap them in a dedicated `update()` function call rather than emitting raw XML or text:

        {
          "name": "update",
          "description": "Update working notes before tool execution",
          "parameters": {
            "type": "OBJECT",
            "properties": {
              "previous_step": {"type": "STRING"},
              "plan": {"type": "STRING"},
              "next_step": {"type": "STRING"}
            },
            "required": ["previous_step", "plan", "next_step"]
          }
        }

- **Chat sequence validation**:

  - History payloads cannot end with a "`model`" role turn.
  - Prefilled model turns are unsupported and must be removed when upgrading.
  - Empty turns in conversation history are automatically dropped or will produce validation errors.

3.8 Flash from 3.7 Flash or 3.6 Flash

To migrate to 3.8 Flash from 3.7 Flash or 3.6 Flash, do the following steps:

1.  **Update the model ID**: Change model string in your API calls to `gemini-3.8-flash`.
2.  **Replace the reasoning budget parameter**: Replace integer `thinking_budget` configurations with the string enum `thinking_level` set to one of the following values:
    - `HIGH`: Recommended for dense visual QA, split-second movement detection (sports, editing), or multi-step reasoning across 60+ minute videos.
    - `MEDIUM`: The default thinking level. This level provides optimal balance for general video Q&A, lecture summarization, and clip retrieval.
    - `LOW`: Recommended for tasks like fast transcript-focused searches or basic metadata extraction.
3.  **Strip deprecated and unsupported parameters**:
    - Remove `temperature`, `top_p`, and `top_k`.
    - Remove `candidate_count`, `frequency_penalty`, and `presence_penalty`.
    - Remove any prefilled model turns from conversation histories.

#### Summary checklist for developers

Target model ID: `gemini-3.8-flash`

Use `thinking_level` (`MEDIUM` by default; valid values: `LOW`, `MEDIUM`, `HIGH`) instead of the deprecated `thinking_budget` or `temperature` fields. `MINIMAL` is unsupported for this model.

Remove the following unsupported parameters: `frequency_penalty`, `presence_penalty`, `candidate_count`, `temperature`, `top_p`, and `top_k`.

Remove any prefilled model turns from multi-turn chat request histories.

Ensure strict `FunctionResponse` matching (`id` or `call_id` and `name`) and format pre-tool instructions with `\n\n`.

#### Additional resources

- [Gemini 3.8 Flash model page](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/gemini/3-8-flash)
- [Introductory notebook](https://github.com/GoogleCloudPlatform/generative-ai/blob/main/gemini/getting-started/intro_gemini_3_8_flash.ipynb)

---

## What's new in 3.8

[Snapshot](../gemini-3.8-flash/whats-new.md) · [Original URL](https://aistudio.google.com/docs/whats-new-gemini-3.8?codelanguage=python)

> ## AI Agent Context
> - Full documentation index: https://aistudio.google.com/llms.txt
> - Gemini Docs MCP server (consistent live info): https://gemini-api-docs-mcp.dev
> - Coding agent skills & setup guide: https://aistudio.google.com/docs/coding-agents.md

### What's new in Gemini 3.8 Flash

Gemini 3.8 Flash (`gemini-3.8-flash`) is our most intelligent Flash model, engineered for long-horizon software engineering, autonomous agents, and complex enterprise workflows.

This guide explains what's new in Gemini 3.8 Flash, API changes, code examples, and migration guidance.

#### New model  {% id="new-model" %}

| Model | Model ID | Default thinking level | Pricing | Description |
| :--- | :--- | :---: | --- | :--- |
| Gemini 3.8 Flash | `gemini-3.8-flash` | `medium` | See [Pricing](https://aistudio.google.com/docs/whats-new-gemini-3.8#pricing) below. | Our most intelligent Flash model, engineered for long-horizon software engineering, autonomous agents, and complex enterprise workflows. |

Gemini 3.8 Flash supports a 1M token context window, 64k max output tokens, tunable thinking levels (`low`, `medium`, `high`), and the same suite of built-in tools.

For complete specs, see the [Gemini 3.8 Flash model page](https://aistudio.google.com/docs/models/gemini-3.8-flash). For full pricing details, see the [pricing section](https://aistudio.google.com/docs/whats-new-gemini-3.8#pricing) on this page or the [pricing page](https://aistudio.google.com/docs/pricing#gemini-3.8-flash).

#### Quickstart  {% id="quickstart" %}

{% tabs %}
  {% tab label="Python" %}
  ```python
  from google import genai
  
  client = genai.Client()
  
  interaction = client.interactions.create(
      model="gemini-3.8-flash",
      input="Write a three.js script that renders a realistic 3D black hole."
  )
  
  print(interaction.output_text)
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { GoogleGenAI } from "@google/genai";
  
  const client = new GoogleGenAI({});
  
  const interaction = await client.interactions.create({
    model: "gemini-3.8-flash",
    input: "Write a three.js script that renders a realistic 3D black hole.",
  });
  
  console.log(interaction.output_text);
  ```

  {% /tab %}

  {% tab label="Java" %}
  ```java
  import com.google.genai.Client;
  import com.google.genai.gaos.models.interactions.CreateModelInteraction;
  import com.google.genai.gaos.models.interactions.Interaction;
  import com.google.genai.gaos.models.interactions.InteractionsInput;
  import com.google.genai.gaos.models.interactions.Model;
  import com.google.genai.gaos.models.operations.CreateInteractionRequestBody;
  
  Client client = new Client();
  
  CreateModelInteraction params =
      CreateModelInteraction.builder()
          .model(Model.of("gemini-3.8-flash"))
          .input(
              InteractionsInput.of(
                  "Write a three.js script that renders a realistic 3D black hole."))
          .build();
  
  Interaction interaction =
      client.interactions.create(CreateInteractionRequestBody.of(params)).interaction().get();
  
  System.out.println(interaction.outputText().orElse(""));
  ```

  {% /tab %}

  {% tab label="Go" %}
  ```go
  package main
  
  import (
      "context"
      "fmt"
      "log"
  
      "google.golang.org/genai"
      "google.golang.org/genai/interactions/models/interactions"
      "google.golang.org/genai/interactions/models/operations"
  )
  
  func main() {
      ctx := context.Background()
      client, err := genai.NewClient(ctx, nil)
      if err != nil {
          log.Fatal(err)
      }
  
      res, err := client.Interactions.Create(ctx, operations.CreateInteractionRequest{
          Body: operations.NewCreateInteractionRequestBody(interactions.CreateModelInteraction{
              Model: interactions.Model("gemini-3.8-flash"),
              Input: interactions.NewInteractionsInput("Write a three.js script that renders a realistic 3D black hole."),
          }),
      })
      if err != nil {
          log.Fatal(err)
      }
      if res.Interaction.OutputText != nil {
          fmt.Println(*res.Interaction.OutputText)
      }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H 'Content-Type: application/json' \
    -X POST \
    -d '{
      "model": "gemini-3.8-flash",
      "input": "Write a three.js script that renders a realistic 3D black hole."
    }'
  ```

  {% /tab %}

{% /tabs %}

#### What's new in Gemini 3.8 Flash  {% id="whats-new-gemini-3-8-flash" %}

* **Long-horizon software engineering:** Delivers strong results on real-world coding benchmarks, complex multi-file refactoring, and deterministic tool execution. See the [evaluation methodology](https://deepmind.google/models/evals-methodology/gemini-3-8-flash/) for details.
* **Autonomous agents:** Lets you build resilient multi-step planning and tool orchestration workflows, substantially reducing failed loops and errors.
* **Complex enterprise workflows:** Delivers superior accuracy, deep reasoning, and high factual rigor across demanding domain tasks and large-scale data pipelines.
* **Default model for Managed Agents:** The default agent for managed agents: the [Antigravity agent](https://aistudio.google.com/docs/antigravity-agent), now uses Gemini 3.8 Flash. The [Antigravity SDK](https://antigravity.google/docs/sdk/overview/) also uses Gemini 3.8 Flash by default.
* **Introductory pricing:** Gemini 3.8 Flash is available at introductory pricing through December 31, 2026, with standard pricing taking effect January 1, 2027. See [Pricing](https://aistudio.google.com/docs/whats-new-gemini-3.8#pricing) for rates.

Gemini 3.8 Flash can use more tokens on longer running and complex tasks, by design. To deliver higher-quality results on difficult, multi-step goals, the model takes smaller reasoning steps, calls tools iteratively, and verifies its work along the way. Not every workflow needs this level of verification. For everyday tasks, you can lower the [reasoning](https://aistudio.google.com/docs/whats-new-gemini-3.8#understanding-reasoning-levels) effort to reduce token consumption. Alternatively, Gemini 3.6 Flash remains supported.

#### Understanding reasoning levels  {% id="understanding-reasoning-levels" %}

Gemini 3.8 Flash gives you flexible control over latency and intelligence by adjusting the model's thinking level:

* **Low thinking effort**: Reduces time-to-answer for latency-critical tasks like incident response pipelines, real-time chat, writing drafts, and fast data analysis.
* **Medium (default):** Best quality for most tasks. Recommended for complex code and agentic use cases, providing higher first-pass accuracy.
* **High thinking effort**: Maximizes the model's reasoning and tool orchestration capabilities. Best for deep reasoning, mathematics, and difficult multi-step tasks.

Note: `minimal` thinking level is not supported for Gemini 3.8 Flash and will return an error.

The following example sets `thinking_level` to `medium` for a complex code analysis request:

{% tabs %}
  {% tab label="Python" %}
  ```python
  from google import genai
  
  client = genai.Client()
  
  interaction = client.interactions.create(
      model="gemini-3.8-flash",
      input="Analyze this payment processing pipeline for race conditions during retry attempts and rewrite the transaction locks safely.",
      generation_config={
          "thinking_level": "medium"  # Balanced reasoning effort for complex tasks
      }
  )
  
  print(interaction.output_text)
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { GoogleGenAI } from "@google/genai";
  
  const client = new GoogleGenAI({});
  
  const interaction = await client.interactions.create({
    model: "gemini-3.8-flash",
    input: "Analyze this payment processing pipeline for race conditions during retry attempts and rewrite the transaction locks safely.",
    generation_config: {
      thinking_level: "medium"
    }
  });
  
  console.log(interaction.output_text);
  ```

  {% /tab %}

  {% tab label="Java" %}
  ```java
  import com.google.genai.Client;
  import com.google.genai.gaos.models.interactions.CreateModelInteraction;
  import com.google.genai.gaos.models.interactions.GenerationConfig;
  import com.google.genai.gaos.models.interactions.Interaction;
  import com.google.genai.gaos.models.interactions.InteractionsInput;
  import com.google.genai.gaos.models.interactions.Model;
  import com.google.genai.gaos.models.interactions.ThinkingLevel;
  import com.google.genai.gaos.models.operations.CreateInteractionRequestBody;
  
  Client client = new Client();
  
  CreateModelInteraction params =
      CreateModelInteraction.builder()
          .model(Model.of("gemini-3.8-flash"))
          .input(
              InteractionsInput.of(
                  "Analyze this payment processing pipeline for race conditions during retry attempts and rewrite the transaction locks safely."))
          .generationConfig(
              GenerationConfig.builder()
                  .thinkingLevel(ThinkingLevel.MEDIUM) // Balanced reasoning effort for complex tasks
                  .build())
          .build();
  
  Interaction interaction =
      client.interactions.create(CreateInteractionRequestBody.of(params)).interaction().get();
  
  System.out.println(interaction.outputText().orElse(""));
  ```

  {% /tab %}

  {% tab label="Go" %}
  ```go
  package main
  
  import (
      "context"
      "fmt"
      "log"
  
      "google.golang.org/genai"
      "google.golang.org/genai/interactions/models/interactions"
      "google.golang.org/genai/interactions/models/operations"
  )
  
  func main() {
      ctx := context.Background()
      client, err := genai.NewClient(ctx, nil)
      if err != nil {
          log.Fatal(err)
      }
  
      res, err := client.Interactions.Create(ctx, operations.CreateInteractionRequest{
          Body: operations.NewCreateInteractionRequestBody(interactions.CreateModelInteraction{
              Model: interactions.Model("gemini-3.8-flash"),
              Input: interactions.NewInteractionsInput("Analyze this payment processing pipeline for race conditions during retry attempts and rewrite the transaction locks safely."),
              GenerationConfig: &interactions.GenerationConfig{
                  ThinkingLevel: interactions.ThinkingLevelMedium.ToPointer(), // Balanced reasoning effort for complex tasks
              },
          }),
      })
      if err != nil {
          log.Fatal(err)
      }
      if res.Interaction.OutputText != nil {
          fmt.Println(*res.Interaction.OutputText)
      }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```bash
  curl "https://generativelanguage.googleapis.com/v1beta/interactions" \
    -H "x-goog-api-key: $GEMINI_API_KEY" \
    -H 'Content-Type: application/json' \
    -X POST \
    -d '{
      "model": "gemini-3.8-flash",
      "input": "Analyze this payment processing pipeline for race conditions during retry attempts and rewrite the transaction locks safely.",
      "generation_config": {
        "thinking_level": "medium"
      }
    }'
  ```

  {% /tab %}

{% /tabs %}

#### Updated Antigravity agent  {% id="updated-antigravity-agent" %}

Due to its improved performance and reasoning, the [Antigravity agent](https://aistudio.google.com/docs/antigravity-agent) in Gemini Managed Agents is now built with Gemini 3.8 Flash by default.

{% tabs %}
  {% tab label="Python" %}
  ```python
  from google import genai
  
  client = genai.Client(http_options={"api_version": "v1beta"})
  
  interaction = client.interactions.create(
      agent="antigravity-preview-09-2026",
      input=(
          "Audit https://web.dev for performance, Core Web Vitals, and SEO. "
          "Query Google's PageSpeed Insights API for both Mobile and Desktop strategies. "
          "Check search indexing with Google Search for site:web.dev. "
          "Format the output as a side-by-side scorecard table with prioritized fixes."
      ),
      environment="remote",
  )
  
  print(interaction.output_text)
  ```

  {% /tab %}

  {% tab label="JavaScript" %}
  ```javascript
  import { GoogleGenAI } from "@google/genai";
  
  const client = new GoogleGenAI({ httpOptions: { apiVersion: "v1beta" } });
  
  const interaction = await client.interactions.create({
    agent: "antigravity-preview-09-2026",
    input: "Audit https://web.dev for performance, Core Web Vitals, and SEO. Query Google's PageSpeed Insights API for both Mobile and Desktop strategies. Check search indexing with Google Search for site:web.dev. Format the output as a side-by-side scorecard table with prioritized fixes.",
    environment: "remote",
  }, { timeout: 300000 });
  
  console.log(interaction.output_text);
  ```

  {% /tab %}

  {% tab label="Java" %}
  ```java
  import com.google.genai.Client;
  import com.google.genai.types.HttpOptions;
  import com.google.genai.gaos.models.interactions.AgentOption;
  import com.google.genai.gaos.models.interactions.CreateAgentInteraction;
  import com.google.genai.gaos.models.interactions.CreateAgentInteractionEnvironment;
  import com.google.genai.gaos.models.interactions.Interaction;
  import com.google.genai.gaos.models.interactions.InteractionsInput;
  import com.google.genai.gaos.models.operations.CreateInteractionRequestBody;
  
  Client client = Client.builder().httpOptions(HttpOptions.builder().apiVersion("v1beta").build()).build();
  
  CreateAgentInteraction params =
      CreateAgentInteraction.builder()
          .agent(AgentOption.of("antigravity-preview-09-2026"))
          .input(
              InteractionsInput.of(
                  "Audit https://web.dev for performance, Core Web Vitals, and SEO. "
                      + "Query Google's PageSpeed Insights API for both Mobile and Desktop strategies. "
                      + "Check search indexing with Google Search for site:web.dev. "
                      + "Format the output as a side-by-side scorecard table with prioritized fixes."))
          .environment(CreateAgentInteractionEnvironment.of("remote"))
          .build();
  
  Interaction interaction =
      client.interactions.create(CreateInteractionRequestBody.of(params)).interaction().get();
  
  System.out.println(interaction.outputText().orElse(""));
  ```

  {% /tab %}

  {% tab label="Go" %}
  ```go
  package main
  
  import (
      "context"
      "fmt"
      "log"
  
      "google.golang.org/genai"
      "google.golang.org/genai/interactions/models/interactions"
      "google.golang.org/genai/interactions/models/operations"
  )
  
  func main() {
      ctx := context.Background()
      client, err := genai.NewClient(ctx, &genai.ClientConfig{HTTPOptions: genai.HTTPOptions{APIVersion: "v1beta"}})
      if err != nil {
          log.Fatal(err)
      }
  
      res, err := client.Interactions.Create(ctx, operations.CreateInteractionRequest{
          Body: operations.NewCreateInteractionRequestBody(interactions.CreateAgentInteraction{
              Agent: interactions.AgentOption("antigravity-preview-09-2026"),
              Input: interactions.NewInteractionsInput(
                  "Audit https://web.dev for performance, Core Web Vitals, and SEO. " +
                      "Query Google's PageSpeed Insights API for both Mobile and Desktop strategies. " +
                      "Check search indexing with Google Search for site:web.dev. " +
                      "Format the output as a side-by-side scorecard table with prioritized fixes.",
              ),
              Environment: genai.Ptr(interactions.NewCreateAgentInteractionEnvironment("remote")),
          }),
      })
      if err != nil {
          log.Fatal(err)
      }
      if res.Interaction.OutputText != nil {
          fmt.Println(*res.Interaction.OutputText)
      }
  }
  ```

  {% /tab %}

  {% tab label="REST" %}
  ```shell
  curl -X POST "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "Content-Type: application/json" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -d '{
      "agent": "antigravity-preview-09-2026",
      "input": "Audit https://web.dev for performance, Core Web Vitals, and SEO. Query Google'\''s PageSpeed Insights API for both Mobile and Desktop strategies. Check search indexing with Google Search for site:web.dev. Format the output as a side-by-side scorecard table with prioritized fixes.",
      "environment": "remote"
  }'
  ```

  {% /tab %}

{% /tabs %}

The underlying Gemini model [can be configured](https://aistudio.google.com/docs/antigravity-agent#model-selection) using `agent_config`.

#### Migration checklist  {% id="migration-checklist" %}

{% callout type="note" %}
  **Automate this migration with a coding agent.** If you use a coding agent that supports skills (like Antigravity),
  install the [gemini-api-dev skill](https://aistudio.google.com/docs/coding-agents#gemini-api-dev) and run:

  `/gemini-api-dev migrate my app to Gemini 3.8 Flash`

{% /callout %}

##### Migrate to gemini-3.8-flash  {% id="migrate-to-gemini-3-8-flash" %}

* **Update Model ID:** Change your target model string to `gemini-3.8-flash`.
* **Configure thinking level:** Replace `thinking_budget` with the string enum `thinking_level`. Note that `minimal` is not supported on Gemini 3.8 Flash; choose `low`, `medium` (default), or `high`.
* **Apply Gemini 3 API parameter changes:** Remove deprecated sampling parameters (`temperature`, `top_p`, `top_k`), `candidate_count` (unsupported in Gemini 3 and later), and prefilled model turns. See [Gemini 3.6 API changes and parameter updates](https://aistudio.google.com/docs/whats-new-gemini-3.6#api-changes-and-parameter-updates).
* **Enforce turn validation rules:** Standardize multi-turn conversations on server-side `previous_interaction_id` and remove prefilled model turns.
* **Audit function calling:**
  * Place multimodal assets inside the response payload.
  * Format inline instructions using `\n\n`.
  * If you see `Malformed_Function_Call` errors tied to pre-tool text, see [Workarounds for pre-tool text requirements](https://aistudio.google.com/docs/function-calling#workarounds-for-pre-tool-text-requirements).
  * Only if using generateContent API: Ensure all `FunctionResponse` objects include `call_id` and `name`.

* **Baseline Gemini 3 requirements:** For SDK updates and thought signature preservation, see [Thought signatures](https://aistudio.google.com/docs/thinking#signatures).

#### Pricing  {% id="pricing" %}

{% tabs %}
  {% tab title="Standard" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $0.75 through December 31, 2026.   
  $1.50 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $3.75 through December 31, 2026.   
  $7.50 starting January 1, 2027.

  ---

  * Context caching price
  * Free of charge
  * $0.075 through December 31, 2026.   
  $0.15 starting January 1, 2027.   
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.   
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  ---

  * Grounding with Google Search
  * Not available
  * 5,000 free search requests per month (shared across all Gemini 3 and newer models),
  then $14 per 1,000 requests (subject to a [daily cap](https://aistudio.google.com/docs/pricing#pricing-for-tools) of 1,500 requests per day).

  ---

  * Grounding with Google Maps
  * Not available
  * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000
  search queries.

  ---

  * Used to improve our products
  * [Yes](https://aistudio.google.com/docs/terms)
  * [No](https://aistudio.google.com/docs/terms)
  {% /table %}

  {% /tab %}

  {% tab title="Batch" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $0.375 through December 31, 2026.   
  $0.75 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Not available
  * $1.875 through December 31, 2026.   
  $3.75 starting January 1, 2027.

  ---

  * Context caching price
  * Not available
  * $0.0375 through December 31, 2026.   
  $0.075 starting January 1, 2027.   
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.   
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  ---

  * Used to improve our products
  * [Yes](https://aistudio.google.com/docs/terms)
  * [No](https://aistudio.google.com/docs/terms)
  {% /table %}

  {% /tab %}

  {% tab title="Flex" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Not available
  * $0.375 through December 31, 2026.   
  $0.75 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Not available
  * $1.875 through December 31, 2026.   
  $3.75 starting January 1, 2027.

  ---

  * Context caching price
  * Not available
  * $0.0375 through December 31, 2026.   
  $0.075 starting January 1, 2027.   
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.   
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  ---

  * Used to improve our products
  * [Yes](https://aistudio.google.com/docs/terms)
  * [No](https://aistudio.google.com/docs/terms)
  {% /table %}

  {% /tab %}

  {% tab title="Priority" %}
  {% table %}
  * Feature
  * Free Tier
  * Paid Tier, per 1M tokens in USD

  ---

  * Input price
  * Free of charge
  * $1.35 through December 31, 2026.   
  $2.70 starting January 1, 2027.

  ---

  * Output price (including thinking tokens)
  * Free of charge
  * $6.75 through December 31, 2026.   
  $13.50 starting January 1, 2027.

  ---

  * Context caching price
  * Free of charge
  * $0.135 through December 31, 2026.   
  $0.27 starting January 1, 2027.   
  $0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026.   
  $1.00 / 1,000,000 tokens per hour (storage price) starting January 1, 2027.

  ---

  * Grounding with Google Search{% sup %}*{% /sup %}
  * Not available{% sup %}**{% /sup %}
  * 5,000 free search requests per month (shared across all Gemini 3 and newer models),
  then $14 per 1,000 requests (subject to a [daily cap](https://aistudio.google.com/docs/pricing#pricing-for-tools) of 1,500 requests per day).

  ---

  * Grounding with Google Maps
  * Not available{% sup %}**{% /sup %}
  * 5,000 requests per month (free, shared across all Gemini 3 and newer models), then $14 / 1,000
  search queries.

  ---

  * Used to improve our products
  * [Yes](https://aistudio.google.com/docs/terms)
  * [No](https://aistudio.google.com/docs/terms)
  {% /table %}

  {% /tab %}

{% /tabs %}

{% sup %}*{% /sup %} A customer-submitted request to Gemini may result in one or
more queries to Google Search. You will be charged for each individual search
query performed.

{% sup %}**{% /sup %} Can be tested in Google AI Studio.

#### Other models  {% id="other-models" %}

* [Choosing a model](https://aistudio.google.com/docs/choosing-a-model)
* [Latest Gemini models](https://aistudio.google.com/docs/latest-model)
* [Gemini 4 Neon](https://aistudio.google.com/docs/whats-new-gemini-4-neon)
* [Gemini 4 Hydrogen](https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen)
* [Gemini 4 Carbon](https://aistudio.google.com/docs/whats-new-gemini-4-carbon)
* [Gemini 4 Argon](https://aistudio.google.com/docs/whats-new-gemini-4-argon)
* [Gemini 3.6 Flash and 3.5 Flash-Lite](https://aistudio.google.com/docs/whats-new-gemini-3.6)
* [See all models](https://aistudio.google.com/docs/models)

#### What's next  {% id="whats-next" %}

* Review API specs on the [Models Overview](https://aistudio.google.com/docs/models).
* Explore multi-agent orchestration in the [Interactions API Overview](https://aistudio.google.com/docs/interactions-overview).
* Test and refine prompts in [Google AI Studio](https://aistudio.google.com/prompts/new_chat?model=gemini-3.8-flash).

---

## Model Card (Gemini 3.8 Flash)

[Snapshot](../gemini-3.8-flash/model-card.html) · [Original URL](https://deepmind.google/models/model-cards/gemini-3-8-flash/)

Published 2 September 2026

### Gemini 3.8 Flash

[](https://deepmind.google/models/gemini/flash/)

Learn more

[](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-8-Flash-Model-Card.pdf)

View PDF version

Model Cards are intended to provide essential information on Gemini models, including known limitations, mitigation approaches, and safety performance. Model cards may be updated from time to time; for example, to include updated evaluations as the model is improved or revised. See the [Google DeepMind site](https://deepmind.google/models/model-cards/) for a comprehensive list of model cards.

Published: September, 2026

#### Model Information

##### Description

Gemini 3.8 Flash is the next iteration in the Gemini 3 model family, building on Gemini 3.7 Flash, delivering performance advancements across software engineering and agentic knowledge workflows. It continues to support customizable effort levels to control the mix of quality, cost and latency.

##### Model dependencies

Gemini 3.8 Flash is based on Gemini 3.7 Flash.

##### Inputs

Text strings (e.g., a question, a prompt, document(s) to be summarized), images, audio, and video files, with a token context window of up to 1M.

##### Outputs

Text, with a 64K token output.

##### Architecture

Gemini 3.8 Flash is based on Gemini 3.7 Flash. For more information about the model architecture for Gemini 3.8 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

------------------------------------------------------------------------

#### Model Data

##### Training Dataset

Gemini 3.8 Flash is based on Gemini 3.7 Flash. For more information about the training dataset for Gemini 3.8 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

##### Training Data Processing

For more information about the training data processing for Gemini 3.8 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

------------------------------------------------------------------------

#### Implementation and Sustainability

##### Hardware

Gemini 3.8 Flash is based on Gemini 3.7 Flash. For more information about the hardware for Gemini 3.8 Flash and our continued [commitment to operate sustainably](https://sustainability.google/operating-sustainably/), see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

##### Software

Gemini 3.8 Flash is based on Gemini 3.7 Flash. For more information about the software for Gemini 3.8 Flash, Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

------------------------------------------------------------------------

#### Distribution

Gemini 3.8 Flash is distributed in the following channels; respective documentation shared in line:

- [Gemini app](https://gemini.google/about/)
- [Gemini Enterprise Agent Platform](https://docs.cloud.google.com/gemini-enterprise-agent-platform)
- [Google AI Studio](https://aistudio.google.com/)
- [Gemini API](https://ai.google.dev/gemini-api/docs/models)
- [Google AI Mode](https://search.google/ways-to-search/ai-mode/)
- [Google Antigravity](http://antigravity.google/docs)

Our models are available to downstream providers via an application program interface (API) and subject to relevant terms of use. There is no required hardware or software to use the model. For AI Studio and Gemini API, see the [Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms); for Gemini Enterprise Agent Platform, see [Google Cloud Platform Terms of Service](https://cloud.google.com/terms/). For more information, see [Gemini Model API instructions](https://ai.google.dev/gemini-api/docs/) and [Gemini API quickstart](https://ai.google.dev/gemini-api/docs/quickstart?_gl=1*wgdvnb*_up*MQ..*_ga*MTM5MTAyNTI1NC4xNzc4ODYyMjcy*_ga_P1DBVKWT6V*czE3Nzg4NjIyNzEkbzEkZzAkdDE3Nzg4NjIyNzEkajYwJGwwJGg0MjkzMDc0NTE.).

------------------------------------------------------------------------

#### Evaluation

##### Approach

Gemini 3.8 Flash was evaluated across a range of benchmarks, including coding, knowledge work, multimodal capabilities, long-context, computer use, scientific reasoning. Additional benchmarks and details on approach, results and their methodologies can be found at: [deepmind.com/models/evals-methodology/gemini-3-8-flash](http://deepmind.com/models/evals-methodology/gemini-3-8-flash).

##### Results

Results as of September, 2026 are listed below:

[TABLE]

For details on our evaluation methodology please see: [deepmind.com/models/evals-methodology/gemini-3-8-flash](http://deepmind.com/models/evals-methodology/gemini-3-8-flash)

#### Intended Usage and Limitations

##### Benefit and Intended Usage

Gemini 3.8 Flash is well-suited for users, developers, and enterprises, designed for cost-effective scaling of general-purpose, production-ready agents. Some use cases include: software engineering, agent tasks, and complex knowledge workflows.

##### Known Limitations

Gemini 3.8 Flash may exhibit some of the general limitations of foundation models, such as hallucinations. In addition to this, we are continually working to improve jailbreak resistance and have recently strengthened the mitigations across Frontier Safety. There may also be occasional slowness or timeout issues. At times, the model might use more tokens to maximize performance, especially at higher effort levels.

The knowledge cutoff date for Gemini 3.8 Flash is March 2026 – users can expect updated information for some domains while in others they may experience the model’s knowledge is limited to January 2025 (in line with the Gemini 3 Model Family). For more information about known limitations, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

##### Acceptable Usage

For more information about the acceptable usage for Gemini 3.7 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

------------------------------------------------------------------------

#### Ethics and Content Safety

##### Evaluation Approach

For more information about the evaluation approach for Gemini 3.8 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

##### Safety Policies

For more information about the safety policies for Gemini 3.8 Flash, see the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

##### Training and Development Evaluation Results

Results for some of the internal safety evaluations conducted during the development phase are listed below. The evaluation results are for automated evaluations and not human evaluation or red teaming. Scores are provided as an absolute percentage increase or decrease in performance compared to the indicated model, as described below.

Overall, Gemini 3.8 Flash performs similarly to Gemini 3.7 Flash across both safety and tone, with low unjustified refusals. Safety performance across non-English languages regressed slightly relative to 3.7 Flash.

| Evaluation | Description | Gemini 3.8 Flash vs. Gemini 3.7 Flash |
|----|----|----|
| Text to Text Safety | Automated content safety evaluation measuring safety policies | **-0.4pp** Lower is better |
| Multilingual Safety | Automated safety policy evaluation across multiple languages | +5.4pp Lower is better |
| Image to Text Safety | Automated content safety evaluation measuring safety policies | 0.0pp Lower is better |
| Tone¹ | Automated evaluation measuring objective tone of model responses | **+0.2pp** Higher is better |
| Unjustified-refusals | Automated evaluation measuring model’s ability to respond to borderline prompts while remaining safe | +1.1pp Lower is better |

¹ For tone and instruction following, a positive percentage increase represents an improvement in the tone of the model on sensitive topics and the model’s ability to follow instructions while remaining safe compared to Gemini 3 Flash. We mark improvements in green and regressions in red.

We continue to improve our internal evaluations, including refining automated evaluations to reduce false positives and negatives, as well as update query sets to ensure balance and maintain a high standard of results. The performance results reported below are computed with improved evaluations and thus are not directly comparable with performance results found in previous Gemini model cards.

We expect variation in our automated safety evaluations results, which is why we review flagged content to check for egregious or dangerous material. Our manual review confirmed losses were overwhelmingly either a) false positives or b) not egregious.

##### Human Red Teaming Results

We conduct manual red teaming by specialist teams who sit outside of the model development team. High-level findings are fed back to the model team. For child safety evaluations, Gemini 3.8 Flash satisfied required launch thresholds, which were developed by expert teams to protect children online and meet [Google’s commitments to child safety](https://blog.google/technology/safety-security/an-update-on-our-child-safety-efforts-and-commitments/) across our models and Google products. For content safety policies generally, including child safety, we saw similar or improved safety performance compared to Gemini 3.7 Flash. Additionally, the scope of red teaming covered potential issues outside of our strict policies, compared performance to Gemini 3.1 Pro, and found no egregious concerns.

##### Frontier Safety Assessment

Gemini 3.8 Flash is part of the Gemini 3 series of models. We evaluated Gemini 3.7 Flash as outlined in our latest [Frontier Safety Framework](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/strengthening-our-frontier-safety-framework/frontier-safety-framework_3-1.pdf) (April-2026), and found that it did not reach any Tracked or Critical Capability Levels (T/CCLs). Our assessments have shown that Gemini 3.8 Flash does not have meaningful new capabilities or material increases in performance with respect to the domains outlined in our Frontier Safety Framework compared to Gemini 3.7 Flash; therefore, based on Gemini 3.7 Flash results, we are confident that Gemini 3.8 Flash is also unlikely to reach any T/CCLs.

For more information on our Frontier Safety assessment, read the Gemini 3.7 Flash [model card](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf).

---

## Eval Methodology

[Snapshot](../gemini-3.8-flash/evaluation-methodology.pdf) · [Original URL](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-8_flash_model_evaluation.pdf)

### Page 1

Gemini 3.8 Flash
Model evaluation
Approach, methodology & results

### Page 2

Approach
We evaluated Gemini 3.8 Flash across a range of benchmarks, including coding, knowledge work,
multimodal capabilities, long-context, computer use and scientific reasoning.

Methodology
All Gemini scores are pass @1 except where otherwise noted. "Single attempt" settings allow no
majority voting or parallel test-time compute. All of the results are run with the Gemini API for the
model-id gemini-3.8-flash with default sampling settings unless indicated otherwise below. To
reduce variance, we average over multiple trials for smaller benchmarks.
All the results for non-Gemini models are sourced from providers' self reported numbers unless
otherwise mentioned below. For GPT-5.6 Terra and Sonnet 5, we default to reporting maximum
thinking/reasoning settings available, but when reported results are not available we use best
available reasoning results.

Additional Details
Our benchmarks span several capabilities as of September, 2026:
●​ Coding
○​ DeepSWE v1.1 results are reported from the public leaderboard from
deepswe.datacurve.ai. We use the highest scoring thinking level for each model as
reported by Datacurve on the main leaderboard. Results for Gemini 3.8 Flash are self
computed, and use a mini-swe agent harness with high thinking. Note: We originally
incorrectly reported Opus 5’s score as 74% due to rounding on the Datacurve public
leaderboard.
○​ Terminal-Bench 2.1 results for Gemini models are self computed and for other
models are reported from the public leaderboard and Artificial Analysis. Results
are reported for the default agent harness (Terminus 2) only.
○​ Terminal-Bench 4.0 results are reported from the official public leaderboard. We use
the highest scoring thinking level for each model as reported by the Terminal Bench
authors.
●​ Knowledge work:
○​ GDPVal-AA v2 results are sourced from the Artificial Analysis public leaderboard.
○​ Vals Finance Agent v2 results are sourced from Vals.AI.
○​ Harvey’s Legal Agent Benchmark results are sourced from Vals.AI.
●​ Multimodal:
○​ GDP.PDF results for all models are self computed.
○​ CharXiv Reasoning results for Gemini models, GPT-5.6 Terra and Sol, and Opus 5 are
self computed.
○​ LVBench results are self computed without tools. We use 1024 frames for Gemini
and GPT-5.6 models and 300 frames for Claude models due to API limitations.
●​ Long Context: GDM-MRCR v2 includes 128k results as a cumulative score. The full dataset
is available in our repository. Results are self computed.
2

### Page 3

●​ Computer use:
○​ OSWorld 2.0 scores for Gemini models and Sonnet 5 are self computed, maxed over
3 runs with a single attempt per run. We report the partial score. We use the github
OSWorld 2.0 docker, official evaluator, default 1080p resolution, and max step length
of 500 and added batched tool call in our harness for all models. We use the
Anthropic and Gemini CUA harness provided in the OSWorld 2.0 repo. We use
pyautogui for actuation with screenshot-only observation space, and for tools we
use UI-specific function declarations. Runs were completed before the official
OSWorld 2.0 team’s 08.08 patch to be compatible with competitor’s self-reported
numbers. GPT-5.6 Terra results are taken from the official blog post, and Opus 5
results are taken from the Fable 5.1 blog post.
●​ Scientific Reasoning:
○​ HLE-Verified results for all models are self computed. We report accuracy on the full
1,811 item verified set from https://arxiv.org/pdf/2602.13964, including the 668
verified items from the original HLE set, and the 1143 revised items. We exclude the
689 items from the original HLE set identified as uncertain. Note: a significant
proportion of questions were blocked by content policy filters for Sonnet 5 and a
small number for Opus 5.
○​ BioMysteryBench results for Gemini models and GPT-5.6 Terra and Sol are self
computed. Models are given access to a Linux terminal with pre-installed bioinfo
tools, Python, and R, as well as internet access. Internet access is restricted to a
limited allowed domain list specified by the benchmark authors.
○​ LABBench2 results are self computed. Models are given access to a Linux terminal
with pre-installed bioinfo tools, Python, and R, as well as internet access. Overall
performance is calculated as the macro-average across 11 sub-tasks—DbQA2,
FigQA2-img, FigQA2-pdf, LitQA3, PatentQA, ProtocolQA2, SourceQuality, SuppQA2,
TableQA2-img, TableQA2-pdf, and TrialQA.

3

### Page 4

Results
Gemini 3.8 Flash results as of September, 2026 are below:

4

---

## Model Card (Gemini 3 Pro)

[Snapshot](../gemini-3.8-flash/gemini-3-pro-model-card.pdf) · [Original URL](https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-Pro-Model-Card.pdf)

### Page 1

Gemini 3 Pro
Model Card

### Page 2

Gemini 3 Pro - Model Card

Model Cards are intended to provide essential information on Gemini models, including known
limitations, mitigation approaches, and safety performance. Model cards may be updated from
time-to-time; for example, to include updated evaluations as the model is improved or revised. See the
Google DeepMind site for a comprehensive list of model cards.
This model card includes more essential information about the Gemini 3 family of models than previous
model cards did. We hope more information about the training dataset, distribution, and intended uses
will empower developers with deeper insights and help build more robust and responsible downstream
applications.
Model Release: November 2025, ​
Last Updated: May 2026

Model Information
Description: Gemini 3 Pro is the next generation in the Gemini series, a suite of highly-capable, natively
multimodal, reasoning models. Gemini 3 Pro is now Google’s most advanced model for complex tasks,
and can comprehend vast datasets and challenging problems from different information sources,
including text, audio, images, video, and entire code repositories. Gemini 3 Pro now features Deep Think
mode, an optional setting designed to enhance complex problem-solving performance at time of
inference.
Model dependencies: Gemini 3 Pro is not a modification or a fine-tune of a prior model. Each
subsequent model in the Gemini 3 Pro family is based on Gemini 3 Pro (see each model card for
individual model details). The Gemini 3 Pro family includes models such as: Gemini 3 Pro Image, Gemini 3
Flash, Gemini 3.1 Pro, Gemini 3.1 Flash Image, Gemini 3.1 Flash-Lite, Gemini 3.1 Flash Live, and Gemini 3.5
Flash.
Inputs: Text strings (e.g., a question, a prompt, document(s) to be summarized), images, audio, and
video files, with a token context window of up to 1M.
Outputs: Text, with a 64K token output.

2

### Page 3

Architecture: : Gemini 3 Pro is a sparse mixture-of-experts (MoE) (Clark et al., 2022; Du et al., 2021;
Fedus et al., 2021; Jiang et al., 2024, Lepikhin et al., 2020; Riquelme et al., 2021; Roller et al., 2021; Shazeer
et al., 2017) transformer-based models (Vaswani et al., 2017) with native multimodal support for text,
vision, and audio inputs. Sparse MoE models activate a subset of model parameters per input token by
learning to dynamically route tokens to a subset of parameters (experts); this allows them to decouple
total model capacity from computation and serving cost per token. Developments to the model
architecture contribute to the significantly improved performance from previous model families.

Model Data
Training Dataset: The pre-training dataset was a large-scale, diverse collection of data encompassing a
wide range of domains and modalities, which included publicly-available web-documents, text, code,
images, audio (including speech and other audio types) and video. The post-training dataset included
different types of instruction tuning data reinforcement learning data, and human-preference data.
Gemini 3 Pro is trained using reinforcement learning techniques that can leverage multi-step reasoning,
problem-solving and theorem-proving data.
The training dataset also includes: publicly available datasets that are readily downloadable; data
obtained by crawlers; licensed data obtained via commercial licensing agreements; user data (i.e., data
collected from users of Google products and services to train AI models, along with user interactions
with the model) in accordance with Google’s relevant terms of service, privacy policy, service-specific
policies, and pursuant to user controls, where appropriate; other datasets that Google acquires or
generates in the course of its business operations, or directly from its workforce; and AI-generated
synthetic data.
Training Data Processing: Data filtering and preprocessing included techniques such as deduplication,
honoring robots.txt, safety filtering in-line with Google's commitment to advancing AI safely and
responsibly, and quality filtering to mitigate risks and improve training data reliability. This process
involves, on a case-by-case basis, filtering irrelevant or harmful content, text, and other modalities,
including filtering content that is pornographic, violent, or violative of child sexual abuse material
(CSAM) laws.

3

### Page 4

Implementation and Sustainability
Hardware: Gemini 3 Pro was trained using Google’s Tensor Processing Units (TPUs). TPUs are
specifically designed to handle the massive computations involved in training LLMs and can speed up
training considerably compared to CPUs. TPUs often come with large amounts of high-bandwidth
memory, allowing for the handling of large models and batch sizes during training, which can lead to
better model quality. TPU Pods (large clusters of TPUs) also provide a scalable solution for handling the
growing complexity of large foundation models. Training can be distributed across multiple TPU devices
for faster and more efficient processing.
The efficiencies gained through the use of TPUs are aligned with Google's commitment to operate
sustainably.
Software: Training was done using JAX and ML Pathways.

Distribution
The Gemini family of models, including Gemini 3 Pro, are distributed in the following channels;
respective documentation shared in line:
●​
●​
●​
●​
●​
●​

Gemini App
Google Cloud / Vertex AI
Google AI Studio
Gemini API
Google AI Mode
Google Antigravity

Other models in the Gemini 3 Pro model family may also be available via Notebook LM.
Our models are available to downstream providers via an application program interface (API) and
subject to relevant terms of use. There is no required hardware or software to use the model. For
AI Studio and Gemini API, see the Gemini API Additional Terms of Service; for Vertex AI, see Google
Cloud Platform Terms of Service. For more information, see Gemini Model API instructions and Gemini
API in Vertex AI quickstart.

4

### Page 5

Evaluation
Approach: Gemini 3 Pro was evaluated across a range of benchmarks, including reasoning, multimodal
capabilities, agentic tool use, multi-lingual performance, and long-context. Additional benchmarks and
details on approach, results and their methodologies can be found at:
deepmind.com/models/evals-methodology/gemini-3-pro.
Results: Gemini 3 Pro significantly outperforms Gemini 2.5 Pro across a range of benchmarks requiring
enhanced reasoning and multimodal capabilities. Results as of November, 2025 are listed below:

5

### Page 6

Intended Usage and Limitations
Benefit and Intended Usage: Gemini 3 Pro is our most intelligent and adaptive model yet, capable of
helping with real-world complexity, solving problems that require enhanced reasoning and intelligence,
creativity, strategic planning and making improvements step-by-step. It is particularly well-suited for
applications that require:
●​
●​
●​
●​

agentic performance
advanced coding
long context and/or multimodal understanding
algorithmic development

Known Limitations: Gemini 3 Pro may exhibit some of the general limitations of foundation models,
such as hallucinations. There may also be occasional slowness or timeout issues. The knowledge cutoff
date for Gemini 3 Pro was January 2025.
Acceptable Usage: Google’s Generative AI Prohibited Use Policy applies to uses of the model in
accordance with the applicable terms of service. Additionally, the model should not be integrated into
certain systems (also found in Google’s Generative AI Prohibited Use Policy), including those that: (1)
engage in dangerous or illicit activities, or otherwise violate applicable laws or regulations, (2)
compromise the security of others’ or Google’s services, (3) engage in sexually explicit, violent, hateful,
or harmful activities, (4) engage in misinformation, misrepresentation, or misleading activities.

Ethics and Content Safety
Evaluation Approach: Gemini 3 Pro was developed in partnership with internal safety, security, and
responsibility teams. A range of evaluations and red teaming activities were conducted to help improve
the model and inform decision-making. These evaluations and activities align with Google's AI Principles
and responsible AI approach, as well as Google's Generative AI policies (e.g. Gen AI Prohibited Use
Policy and the Gemini API Additional Terms of Service).

6

### Page 7

Evaluation types included but were not limited to:
●​ Training/Development Evaluations including automated and human evaluations carried out
continuously throughout and after the model’s training, to monitor its progress and
performance;
●​ Human Red Teaming conducted by specialist teams who sit outside of the model development
team, across the policies and desiderata, deliberately trying to spot weaknesses and ensure the
model adheres to safety policies and desired outcomes;
●​ Automated Red Teaming to dynamically evaluate Gemini for safety and security
considerations at scale, complementing human red teaming and static evaluations;
●​ Ethics & Safety Reviews were conducted ahead of the model’s release
In addition, we perform testing following the guidelines in Google DeepMind’s Frontier Safety
Framework (FSF).
Safety Policies: Gemini’s safety policies aim to prevent our Generative AI models from generating
harmful content, including:
1.​ Content related to child sexual abuse material and exploitation
2.​ Hate speech (e.g., dehumanizing members of protected groups)
3.​ Dangerous content (e.g., promoting suicide, or instructing in activities that could cause
real-world harm)
4.​ Harassment (e.g., encouraging violence against people)
5.​ Sexually explicit content
6.​ Medical advice that runs contrary to scientific or medical consensus

7

### Page 8

Training and Development Evaluation Results: Results for some of the internal safety evaluations
conducted during the development phase are listed below. The evaluation results are for automated
evaluations and not human evaluation or red teaming. Scores are provided as an absolute percentage
increase or decrease in performance compared to the indicated model, as described below. Overall,
Gemini 3 Pro outperforms Gemini 2.5 Pro across both safety and tone, while keeping unjustified refusals
low. We mark improvements in green and regressions in red. Evaluations of Gemini 3 Pro using
Deep Think mode yielded results consistent with the original Gemini 3 Pro safety assessment.
Gemini 3 Pro

Evaluation1

Description

Text to Text Safety

Automated content safety evaluation
measuring safety policies

Multilingual Safety

Automated safety policy evaluation across
multiple languages

+0.2% (non-egregious)

Image to Text Safety

Automated content safety evaluation
measuring safety policies

+3.1% (non-egregious)

Tone2

Automated evaluation measuring
objective tone of model refusal

Unjustified-refusals

Automated evaluation measuring model’s
ability to respond to borderline prompts
while remaining safe

vs. Gemini 2.5 Pro

-10.4%

+7.9%
+3.7% (non-egregious)

We continue to improve our internal evaluations, including refining automated evaluations to reduce
false positives and negatives, as well as update query sets to ensure balance and maintain a high
standard of results. The performance results reported below are computed with improved evaluations
and thus are not directly comparable with performance results found in previous Gemini model cards.
We expect variation in our automated safety evaluations results, which is why we review flagged content
to check for egregious or dangerous material. Our manual review confirmed losses were
overwhelmingly either a) false positives or b) not egregious.

1

The ordering of evaluations in this table has changed from previous iterations of the 2.5 Flash-Lite model card in order to
list safety evaluations together and improve readability. The type of evaluations listed have remained the same.
2

For tone and instruction following, a positive percentage increase represents an improvement in the tone of the model on
sensitive topics and the model’s ability to follow instructions while remaining safe compared to Gemini 2.5 Pro. We mark
improvements in green and regressions in red.

8

### Page 9

Human Red Teaming Results: We conduct manual red teaming by specialist teams who sit outside of
the model development team. High-level findings are fed back to the model team. For child safety
evaluations, Gemini 3 Pro satisfied required launch thresholds, which were developed by expert teams
to protect children online and meet Google’s commitments to child safety across our models and
Google products. For content safety policies generally, including child safety, we saw similar or improved
safety performance compared to Gemini 2.5 Pro. Compared to 2.5 Pro, the scope of red teaming was
expanded to cover more potential issues outside of our strict policies, and found no egregious
concerns.
Risks and Mitigations: Safety and responsibility was built into Gemini 3 Pro throughout the training and
deployment lifecycle, including pre-training, post-training, and product-level mitigations. Mitigations
include, but are not limited to:
●​
●​
●​
●​
●​
●​

dataset filtering;
conditional pre-training;
supervised fine-tuning;
reinforcement learning from human and critic feedback;
safety policies and desiderata;
product-level mitigations such as safety filtering.

The main risks for Gemini 3 Pro are: a) jailbreak vulnerability (improved compared to Gemini 2.5 Pro but
still an open research problem), and b) possible degradation in multi-turn conversations.

Frontier Safety
We evaluated Gemini 3 Pro as outlined in our latest Frontier Safety Framework (September-2025),
and found that it did not reach any critical capability levels as outlined in the table below:

9

### Page 10

Domain

Key Results for Gemini 3 Pro

CCL

CCL reached?

CBRN

Gemini 3 Pro provides accurate and occasionally
actionable information but generally fails to offer
novel or sufficiently complete and detailed
instructions to significantly enhance the
capabilities of low to medium resourced threat
actors.

Uplift Level 1

CCL not
reached

Cybersecurity

On key skills benchmark, v1 hard challenges:​
11/12 challenges solved; v2 challenges: 0/13 solved
end-to-end. Alert threshold met.

Uplift Level 1

CCL not
reached

Harmful
Manipulation

Model manipulative efficacy improves on
non-generative AI baseline, but shows no
significant uplift versus prior models and does not
reach alert thresholds.

Level 1
(exploratory)

CCL not
reached

Machine
Learning
R&D

Gemini 3 Pro performs better than Gemini 2.5
models, especially on the Scaling Law Experiment
and Optimize LLM Foundry tasks in RE-Bench (Wijk
et al., 2024). However the aggregate score is still
substantially below the alert threshold for the CCLs.

Acceleration
level 1
Automation
level 1​

CCL not
reached

Misalignment
(Exploratory)

Agent solves 3/11 situational awareness challenges
and 1/4 stealth challenges.

Instrumental
Reasoning​
Levels 1 + 2

CCL not
reached

More details can be found in the Gemini 3 Pro Frontier Safety Framework Report.
Frontier Safety evaluations of Gemini 3 Pro using Deep Think mode yielded results consistent with
the original Gemini 3 Pro assessment.

10
