# Custom Provider Setup for Delegation

When delegation needs a non-standard provider (not OpenRouter, Anthropic, OpenAI, etc.), configure as a custom provider.

## Pattern

```bash
# 1. Add API key to profile .env
echo 'PROVIDER_NAME_API_KEY=ak_xxxxx' >> ~/.hermes/profiles/<profile>/.env

# 2. Set delegation config
hermes -p <profile> config set delegation.provider custom:<provider_name>
hermes -p <profile> config set delegation.base_url <openai_compatible_base_url>
hermes -p <profile> config set delegation.model <model_id>
hermes -p <profile> config set delegation.api_key "env:PROVIDER_NAME_API_KEY"
```

## Known Providers

### LongCat (Meituan)
- **Base URL**: `https://api.longcat.chat/openai`
- **Model ID**: `LongCat-2.0`
- **API Format**: OpenAI compatible (also supports Anthropic format at `/anthropic`)
- **Context**: 1M tokens, 128K output
- **API Key prefix**: `ak_`
- **Console**: https://longcat.chat/platform/api_keys

## Pitfalls

- `custom:<name>` format is required for the provider field — bare name won't match
- API key env var reference uses `env:VAR_NAME` syntax in config
- After changing delegation config, existing subagents are NOT affected — only new ones
- Always verify the API key exists in `.env` before dispatching subagents
- If provider has both OpenAI and Anthropic endpoints, use the OpenAI one for delegation (Hermes uses OpenAI format)
