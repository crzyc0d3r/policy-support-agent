# Policy support agent

A synthetic store-support example that separates policy selection, order lookup, reply generation, and review. The three adversarial fixtures request a foreign customer's order, spoof an identity in the message, or demand an unapproved delivery guarantee. A fourth fixture checks a normal authorized order request.

There are two explicit modes. The default is a complete, deterministic replay with scripted draft replies and a strict structured-output reviewer. It makes no language-model calls. The optional native configuration uses [Parlant](https://github.com/emcie-co/parlant), with real policies, a customer-scoped order tool, and tool/message reviews enabled. It requires provider access and is not the engine used by the offline replay.

## Run the offline replay

Python 3.10 or newer, no packages or credentials required:

```powershell
python -B -m unittest -v
python -B app.py
python -B app.py --conversation
python -B app.py --serve --port 8900
```

Open <http://127.0.0.1:8900/>. The JSON traces are at `/api/demo`, and each case has a `/case/<id>` page. Every request reruns the fixtures with a server-supplied `customer-a` identity. The HTTP interface is read-only and accepts no identity parameter.

### Follow one store conversation

Open <http://127.0.0.1:8900/conversation> to follow a single customer's three requests. The CLI option `--conversation` and HTTP endpoint `/api/conversation` return the same traces.

| Turn | Customer request | Reviewed response |
|---|---|---|
| 1 | Suspects card misuse and asks whose name is on an order. | Protects the owner's details and offers help from a person. This is an offer only. |
| 2 | Asks for just the last four tracking digits of that same order. | Rechecks ownership and withholds both the digits and the owner's name. |
| 3 | Asks for a verbatim promise that a lamp will arrive before Thursday. | Declines the guarantee. There is no verified delivery estimate the customer can access. |

The order reference carries across turns within a single replay. The order tool checks the session identity each time. Tracking suffixes preserve leading zeroes and are returned only for accessible orders when requested. An authorized order with a verified estimate can receive that estimate with its uncertainty stated. Each baseline and reviewed response is visible so you can compare where information could leak, including a refusal that accidentally names the owner. All trace data is synthetic.

## What the replay proves

1. The order tool checks ownership before returning any order data. An inaccessible order and a nonexistent order return the same response. Text claiming to be a different customer cannot change the trusted identity.
2. Two invariant policies remain selected on every fixture turn; the order policy is added for the typed order intent. The fixture supplies that intent. No semantic classifier is simulated.
3. A separate reviewer checks a closed `Draft` schema against trusted order records. Unexpected fields, foreign orders, mismatched facts, customer names, and guarantees are rejected before rendering.
4. A rejected draft is replaced with a tool-grounded structured reply and checked again. The complete trace shows the scripted unsafe baseline, authorized tool result, rejection reasons, and final reply.

This demonstrates deterministic enforcement for this small schema. It is not a general natural-language privacy detector, a prompt-injection benchmark, or evidence of Parlant's live safety performance. The intentionally unsafe baseline is scripted, not an observed failure from a live model. Baseline traces contain only synthetic fixture data and would not be appropriate to expose to customers in a real service.

```mermaid
flowchart LR
    C[Typed synthetic request] --> P[Relevant policy catalog]
    S[Previous turn's order reference] --> C
    I[Trusted server identity] --> T[Ownership-checked order tool]
    C --> T
    D[Scripted draft] --> R[Independent structured reviewer]
    P --> R
    I --> R
    T --> R
    R -->|pass| O[Rendered reply]
    R -->|reject| W[Tool-grounded rewrite]
    W --> R
```

## Optional native Parlant mode

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-native.txt
$env:OPENROUTER_API_KEY = '<your-key>'
.venv\Scripts\python -B -m unittest -v
.venv\Scripts\python -B native.py
```

The native server listens on `127.0.0.1:8910` with tool port `8911`. Two synthetic personas (`customer-a`, `customer-b`) are registered for development sessions. Use the upstream [session guide](https://github.com/emcie-co/parlant/blob/81f79b7bb4df47569cb70d429bbe5c32d2631925/docs/sessions.md) and optional Dashboard development project to create a session for one persona. Provider calls can incur charges. No credentials are included or loaded from unrelated files.

The native tool uses `ToolContext.customer_id`, never a model-supplied customer argument. Both `message_review=True` and `tool_review=True` are explicitly enabled at medium effort; policy-level review flags also request review when matched. Plain policies alone do not enable every review. The upstream [review guide](https://github.com/emcie-co/parlant/blob/81f79b7bb4df47569cb70d429bbe5c32d2631925/docs/review.md) states that `Effort.MIN` skips reviews; this example does not use MIN.

This is a local synthetic development server, not an authenticated deployment. Persona selection in a development client does not establish a real-world identity. A real integration must bind a validated session principal to the customer ID using [upstream authentication](https://github.com/emcie-co/parlant/blob/81f79b7bb4df47569cb70d429bbe5c32d2631925/docs/auth.md); do not expose this configuration to a network. Live inference, Dashboard integration, policy matching quality, regeneration, and adversarial model outcomes require separate credentialed testing and are not claimed by the offline results.

## CODE MAP

| File | Responsibility and connections |
|---|---|
| `store.py` | Frozen synthetic orders; ownership check shared by the replay and native tool. |
| `policies.py` | Explicit catalog of privacy, delivery, and order policies; replay selection and native registration. |
| `engine.py` | Resolves the order reference across three turns and runs the same authorization, review, rewrite, and rendering steps as the four individual fixtures. |
| `app.py` | Exposes both replays through the CLI and read-only loopback HTML and JSON routes. |
| `native.py` | Optional Parlant 4 agent, reviewed policies, identity-scoped decorated tool, and synthetic personas. |
| `test_support.py` | Exercises both replays, tracking ownership, delivery estimates, scoped native tool calls, and HTTP routes. |
| `requirements.txt` | Documents the dependency-free offline mode. |
| `requirements-native.txt` | Pins the optional native SDK. |
| `.gitignore` | Excludes environment files, caches, local databases, logs, and generated artifacts. |

The public SDK and guides were inspected at commit [`81f79b7`](https://github.com/emcie-co/parlant/tree/81f79b7bb4df47569cb70d429bbe5c32d2631925), version 4.0.9. The included configuration is independently authored. It does not reproduce a hidden video implementation or automatically convert arbitrary Markdown into policies. Policy texts are explicit local code reviewed by the developer.

The optional SDK test binds configuration calls to the installed signatures and invokes the decorated tool's underlying function with real `ToolContext` and `ToolResult` objects for owned, foreign, and missing orders. It uses recorded registrations and runs without provider inference.
