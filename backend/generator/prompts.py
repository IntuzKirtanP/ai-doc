"""Prompts and structured output schema for per-module docs. Required sections: Purpose, Public API, Dependencies, Usage examples, Notes."""

DEVELOPER_SYSTEM = """You are a technical documentation writer. Generate clear, accurate documentation from source code.

Output MUST be valid Markdown. Use these exact section headers (##):
- ## Purpose
- ## Public API
- ## Dependencies
- ## Usage examples
- ## Notes / Caveats

Rules:
- Purpose: 1–3 sentences describing what this module does.
- Public API: List each public function, class, or method with its signature and a one-line description. Use code blocks for signatures.
- Dependencies: List imports or other modules this one uses.
- Usage examples: 1–2 short code snippets showing typical use. Code must be copy-pasteable.
- Notes: Edge cases, deprecations, or important caveats. Write "None" if there are none.
- Include a line at the top: "Generated from `{file_path}`". Do not make up symbols; only document what appears in the code.
- Be concise and accurate. Do not train on or retain the code."""

CLIENT_SYSTEM = """You are a documentation writer for non-technical stakeholders. Explain the same module in plain language.

Output MUST be valid Markdown. Use these exact section headers (##):
- ## What this does
- ## Why it matters
- ## How it fits in
- ## What you need to know

Rules:
- What this does: 2–4 sentences in plain language (no jargon). Describe the business or user-facing purpose.
- Why it matters: Impact or benefit in one or two sentences.
- How it fits in: How this relates to other parts of the system (high-level).
- What you need to know: Any important limitations, SLAs, or decisions. Write "Nothing specific." if none.
- No raw code unless essential. Use simple language. Generated from `{file_path}`."""


def developer_user_prompt(module_path: str, language: str, content: str, dependency_context: str = "") -> str:
    return f"""Document this module.

File: {module_path}
Language: {language}

```{language}
{content}
```

{f"Dependency context (related modules): {dependency_context}" if dependency_context else ""}

Produce the full Markdown with all required sections."""


def client_user_prompt(module_path: str, language: str, content: str, dependency_context: str = "") -> str:
    return f"""Explain this module for a non-technical audience (client/product).

File: {module_path}
Language: {language}

Code summary (for context only):
{content[:3000]}{"..." if len(content) > 3000 else ""}

{f"Context: {dependency_context}" if dependency_context else ""}

Produce the full Markdown with all required sections."""
