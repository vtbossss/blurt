# Sarvam docs guide

Read this before writing any code that calls Sarvam. It lists the pages Blurt needs
first. [all-pages.md](all-pages.md) has every page for every service.

Checked on Dec 26, 2026. These docs change, so open the live page before relying on
a limit, a parameter or a model name.

## How to look something up

- Add `.md` to any docs page link to read it as plain Markdown.
- [llms.txt](https://docs.sarvam.ai/llms.txt) is Sarvam's own index for AI tools.
- [Docs MCP server](https://docs.sarvam.ai/_mcp/server) searches the docs from Claude
  Code. It needs no key.
- Exact request and response shapes:
  [OpenAPI](https://docs.sarvam.ai/openapi/apis.json) for normal calls,
  [AsyncAPI](https://docs.sarvam.ai/asyncapi.json) for WebSockets.

## What Blurt uses

| Step | Service | Guide | Endpoint |
|---|---|---|---|
| Your voice becomes text | Saaras | [Overview](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/overview), [which API to use](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/which-api-to-use) | [Transcribe](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe) |
| Text becomes takeaways, then a recap | Sarvam 105B | [Model](https://docs.sarvam.ai/api/token-factory/models/sarvam-105b), [chat completions](https://docs.sarvam.ai/api/token-factory/chat-completions) | [Chat completions v2](https://docs.sarvam.ai/api-reference/chat/chat-completions-v2) |
| The takeaways that matter most are chosen | Sarvam Prism | [Model](https://docs.sarvam.ai/api/token-factory/models/sarvam-prism), [Decisions API](https://docs.sarvam.ai/api/token-factory/decisions-api) | [Decisions](https://docs.sarvam.ai/api-reference/decisions/systemone) |
| The recap is spoken | Bulbul | [Overview](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/overview), [voices](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices) | [Convert](https://docs.sarvam.ai/api-reference/text-to-speech/convert) |

For every call: [quickstart](https://docs.sarvam.ai/api/getting-started/quickstart),
[authentication](https://docs.sarvam.ai/api-reference/authentication),
[SDKs](https://docs.sarvam.ai/api/getting-started/sdks),
[model names](https://docs.sarvam.ai/api/getting-started/models),
[languages](https://docs.sarvam.ai/api/getting-started/supported-languages),
[rate limits](https://docs.sarvam.ai/api/getting-started/rate-limits),
[errors](https://docs.sarvam.ai/api/getting-started/errors-troubleshooting) and
[pricing](https://docs.sarvam.ai/api/getting-started/pricing).

## What could help later

| Service | What it could do for Blurt | Start here |
|---|---|---|
| Dictate | Speech to clean text in one call, without the "um"s. Takes files up to 1 hour as a job, so long recordings need no splitting | [Overview](https://docs.sarvam.ai/api/api-guides-tutorials/dictate/overview) |
| Transliteration | Turn a recap in native script into English letters, for the text on screen | [Guide](https://docs.sarvam.ai/api/api-guides-tutorials/text-processing/transliteration) |
| Document AI | Read the photo of a chapter summary | [Overview](https://docs.sarvam.ai/doc-ai/getting-started/overview) |
| Decisions | Yes/no, choice and score answers, such as checking a recap before it is spoken | [Guide](https://docs.sarvam.ai/api/token-factory/decisions-api) |
| Embeddings | Link ideas across books | [Guide](https://docs.sarvam.ai/api/token-factory/embeddings-api) |
| Voice cloning | A recap in a chosen voice | [Overview](https://docs.sarvam.ai/api/api-guides-tutorials/voice-cloning/overview) |

## Easy to get wrong

- **Key:** send it in the `api-subscription-key` header, from the backend only.
- **Speech to text model:** use `saaras:v4`. The older `saaras:v3` is legacy.
- **30 seconds:** the normal transcribe call takes no more. Batch takes up to 2 hours.
- **Audio formats:** transcribe lists MP4/M4A and WebM, which is what phones and
  browsers usually record. We still need to test real recordings.
- **Hint words:** transcribe takes up to 50 `keyterms`. Send the book title and author.
- **Odia:** the code is `od-IN` for transcribe and text to speech, but `or-IN` for
  realtime speech to text, Dictate, Dubbing and Document Translation.
- **Voices:** use `bulbul:v4-flash`. Its voices are made for one language each, like
  `roopa_hi_companion`, and do not work with `bulbul:v3`. Send the text as `text`, up to 2,500 letters.
- **Native script:** Bulbul sounds worse with Indian words in English letters. See
  [decision 3](../decisions/0003-voice-and-language.md).
- **Chat:** Sarvam 105B takes no language code. Write the prompt in the language you
  want back.
- **Transliteration:** at most 1,000 characters per request.
- **Privacy:** a workspace keeps its data forever until its owner
  [sets a retention period](https://docs.sarvam.ai/api/platform/data-retention).

## Never add here

The name or docs link of any model we have early access to. This repo is public.
