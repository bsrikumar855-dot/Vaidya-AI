# LLM providers

`create_provider(name, model)` builds an adapter for `groq`, `gemini`, `openai` or `local`. All use the OpenAI chat-completions format (Gemini through Google's compatible endpoint). Keys come from `GROQ_API_KEY`, `GEMINI_API_KEY` and `OPENAI_API_KEY`. Nothing is configured by default.

Callers check `external_refusal` before sending: an external provider needs `allow_external_providers` and data classified `SYNTHETIC` or `DEIDENTIFIED`. Cost is 0 unless a price is configured.

Live tests: `VAIDYA_LIVE_LLM=1`. OpenAI and local endpoints have not been called live.
