"""The one place V2 calls Claude.

Every skill is one call: a system prompt that doesn't change between calls (so it is cached), the
inputs as the user's message, and a JSON schema the answer must fit (structured outputs,
`output_config.format`). The answer comes back as a dict, and anything else raises one of the errors
below, which agent.py turns into what the writer sees. A refused request is re-run on another model
by the API itself (`fallbacks: "default"`). Timings and token counts go to the log; the copy never does.
"""
import json
import logging
import os
import time

from . import DEFAULT_EFFORT, DEFAULT_MODEL

log = logging.getLogger("v2.claude")

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ClaudeError(Exception):
    """Something kept Claude's answer from arriving; the message is fit to show the writer."""


class NotConfigured(ClaudeError):
    pass


class Refused(ClaudeError):
    pass


class CutOff(ClaudeError):
    pass


class BadAnswer(ClaudeError):
    pass


class Unavailable(ClaudeError):
    pass


# what structured outputs don't accept in a schema (the SDK strips some and checks them itself;
# V2's schemas simply don't use them)
UNSUPPORTED = {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minLength",
               "maxLength", "pattern", "minItems", "maxItems", "uniqueItems", "minProperties", "maxProperties"}


def schema_problems(schema, path="$"):
    """What in a schema structured outputs would refuse or quietly drop: an object without
    additionalProperties false, or a constraint keyword it doesn't support."""
    out = []
    if isinstance(schema, dict):
        for k in UNSUPPORTED & schema.keys():
            out.append(f"{path}: “{k}” is not supported")
        if schema.get("type") == "object" or "properties" in schema:
            if schema.get("additionalProperties") is not False:
                out.append(f"{path}: an object needs additionalProperties false")
        for k, v in schema.items():
            if k in ("properties", "$defs", "definitions") and isinstance(v, dict):
                for name, sub in v.items():
                    out += schema_problems(sub, f"{path}.{name}")
            elif k in ("items", "anyOf", "allOf", "oneOf"):
                for i, sub in enumerate(v if isinstance(v, list) else [v]):
                    out += schema_problems(sub, f"{path}.{k}[{i}]")
    return out


def api_key():
    """The Anthropic key: ANTHROPIC_API_KEY where the server sets it (Render), else V2_ANTHROPIC_API_KEY,
    the name to give it in a Claude Code cloud environment, whose sessions never see ANTHROPIC_API_KEY."""
    return os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("V2_ANTHROPIC_API_KEY") or ""


class Claude:
    """Claude, as the skills use it: ask(skill, system, user, schema) -> dict."""

    def __init__(self, model=None, effort=None, client=None, timeout=90):
        self.model = model or os.environ.get("CLAUDE_MODEL_V2") or DEFAULT_MODEL
        self.effort = effort or os.environ.get("CLAUDE_EFFORT_V2") or DEFAULT_EFFORT
        self.timeout = timeout
        self._client = client
        self.spent = []                                # (skill, tokens in, tokens out, tokens read from cache)

    def client(self):
        if self._client is None:
            key = api_key()
            if not key:
                raise NotConfigured("Claude is not configured on this server: ANTHROPIC_API_KEY is not set.")
            import anthropic
            self._client = anthropic.Anthropic(api_key=key)
        return self._client

    def ask(self, skill, system, user, schema, max_tokens=4000):
        import anthropic
        problems = schema_problems(schema)
        if problems:
            raise ValueError(f"{skill}: schema not fit for structured outputs: {problems}")
        kwargs = dict(
            model=self.model, max_tokens=max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        client = self.client().with_options(timeout=self.timeout)
        t0 = time.time()
        try:
            try:
                response = client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
            except TypeError:                          # an SDK without the fallbacks parameter
                response = client.messages.create(**kwargs)
        except anthropic.AuthenticationError:
            raise NotConfigured("The server's Anthropic key was rejected.")
        except anthropic.RateLimitError:
            raise Unavailable("Claude is busy; try again in a moment.")
        except anthropic.APIStatusError as e:
            raise Unavailable(f"Claude answered {e.status_code}; try again in a moment.")
        except anthropic.APIConnectionError:
            raise Unavailable("Claude could not be reached; try again in a moment.")
        usage = getattr(response, "usage", None)
        self.spent.append((skill, getattr(usage, "input_tokens", 0) or 0, getattr(usage, "output_tokens", 0) or 0,
                           getattr(usage, "cache_read_input_tokens", 0) or 0))
        log.info("claude %s model=%s effort=%s stop=%s in=%s out=%s %.1fs", skill, self.model, self.effort,
                 response.stop_reason, getattr(usage, "input_tokens", "?"), getattr(usage, "output_tokens", "?"), time.time() - t0)
        if response.stop_reason == "refusal":
            raise Refused("Claude declined to write this.")
        if response.stop_reason == "max_tokens":
            raise CutOff("Claude's answer was cut off before the end.")
        text = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            raise BadAnswer("Claude's answer was not the JSON asked for.")
        if not isinstance(data, dict):
            raise BadAnswer("Claude's answer was not the JSON asked for.")
        return data
