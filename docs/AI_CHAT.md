# AI chat: how to connect a model

The chat interface is finished and works on every page. No model is connected.
Until one is, the chat answers only plain look-ups (a district or an indicator by
name) straight from the published data, and says so in its header.

| File | Purpose |
|---|---|
| `chat-config.js` | The one setting: the address of your server |
| `chat.js` | Interface, data tools, connection |
| `chat.css` | Appearance |
| `data/ai_catalog.json` | Indicator names, units, boundary breaks. Rebuild with `python scripts/build_ai_catalog.py` when the panel or codebook changes |

## To connect

1. Run a small server that implements the protocol below and calls your AI provider.
2. Keep the provider key in that server's environment. **Never put it in this
   repository or in `chat-config.js`: every visitor can read those files.**
3. Set `endpoint` in `chat-config.js` to the server's HTTPS address.

GitHub Pages serves files only, so the server needs separate hosting.

## Protocol

The browser sends `POST` with JSON. The first request of a turn:

```json
{"conversation_id": null, "lang": "uz",
 "context": {"page": "map.html", "soato": "1718401"},
 "message": "Eng yuqori maosh qayerda?"}
```

`lang` is `uz`, `cy` (Uzbek Cyrillic), `ru`, `en` or `kaa`. `soato` is the district
on screen, or `null`.

The server replies with newline-delimited JSON, flushed line by line:

| Event | Meaning |
|---|---|
| `{"type":"start","conversation_id":"..."}` | Id the browser sends back from now on |
| `{"type":"text","text":"..."}` | Next piece of the answer |
| `{"type":"tool_call","id":"...","name":"...","input":{}}` | The model wants site data |
| `{"type":"error","message":"..."}` | The turn failed; the visitor sees a retry button |
| `{"type":"done"}` | Required last line |

After `done`, the browser runs any tool calls and sends a new `POST`, with
`tool_results` in place of `message`:

```json
{"conversation_id": "...", "lang": "uz", "context": {},
 "tool_results": [{"id": "...", "result": {}}]}
```

A failed tool has `"is_error": true` and a text `result`. The exchange repeats until
a reply has no tool calls, with at most 8 requests per question.

Text may contain paragraphs, `- ` and `1. ` lists and `**bold**`. Everything is
inserted as text, so HTML in an answer is shown, not run.

The server stores the message history by `conversation_id`. A visitor can stop a
reply or lose the connection between a tool call and its result. When the next
`message` arrives, drop or close that unfinished call before calling the provider.

## Tools

`list_indicators`, `find_districts`, `get_district`, `rank_districts`,
`compare_districts`, `get_series`. They cover the SIAT district panel, not the
satellite, budget or projection files.

To get the definitions for the server, run this in the browser console on any page:

```js
copy(JSON.stringify(OTChatTools.definitions, null, 2))
```

Each has `name`, `description` and `input_schema` (JSON Schema). Rename the fields if
your provider expects others. Keep the definitions on the server; do not accept them
from the browser. The last four tools also draw a card under the answer.

## Rules for the system prompt

- Take every figure from a tool result. Give its year and source (SIAT).
- A missing value is "no data", never zero and never an estimate.
- Rank 1 means the highest value, not the best district.
- Do not describe a change across a `boundary_breaks` year as growth.
- Do not present a regional value as a district value.
- Do not claim causes the data cannot show.
- Answer in the language given by `lang`. If the site has no data on the question, say so.

## Before going public

- Allow requests (CORS) only from the site's own address, for `POST` and `OPTIONS`
  with the `Content-Type` header.
- Limit requests per visitor, message length (the browser stops at 2,000 characters)
  and tool rounds, and set a spending cap with the provider.
- Tool results come from the visitor's browser and can be altered. Treat them as
  untrusted: the server must hold no private data or privileged actions.
- Tell visitors that their questions go to an AI provider, and how long they are kept.
- Have a native speaker check the Karakalpak interface text.
