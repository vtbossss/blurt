# 3. Voice and language rules

- **Date:** 2026-12-26
- **Status:** Accepted. How we split recordings is a proposal until we test it

## Why

People journal by voice in their own language, then hear a recap in it. Sarvam's
models have limits that shape what we can promise and how the backend works.

## Decision

### 1. Promise 10 Indian languages plus English

Never say "any language" in the app, posts or demo. The 10 are Hindi, Bengali,
Gujarati, Kannada, Marathi, Punjabi, Tamil, Telugu, Malayalam and Odia.

[Saaras](https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras)
understands 22 Indian languages, but
[Bulbul](https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul) speaks only
these 10. We could not read a recap back in Urdu or Assamese, for example.

### 2. Native script before speech

Bulbul sounds much worse when Indian words are written in English letters. So the
recap is written in two forms:

| Form | Example | Used for |
|---|---|---|
| Spoken | आपका order confirm हो गया है | Sent to the voice model |
| Shown | Aapka order confirm ho gaya hai | Shown on screen, in the style the reader uses |

The spoken form stays in the backend. The app only gets the text to show.

### 3. Recordings can be longer than 30 seconds

Saaras's quick request takes at most 30 seconds of audio, and several takeaways can
run longer. For the MVP, the backend splits the recording into pieces under 30
seconds and joins the text. It should cut at pauses, so words are not chopped.

Live streaming is the alternative. It is more work, so we leave it for later.

## Check again if

We change a model or its version. These limits come from Sarvam's docs, read on
Dec 26, 2026.
