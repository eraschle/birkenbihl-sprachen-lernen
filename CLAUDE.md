# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Birkenbihl is a Python application that digitizes the Vera F. Birkenbihl language learning method. The app provides dual translations (natural + word-by-word) to help users understand foreign language structure, particularly for English/Spanish → German.

## ⚠️ Pre-Release Project - No Legacy Code Policy

**IMPORTANT: This application has NEVER been released to production or end users.**

**Implications:**
- ❌ **NO legacy code exists** - There are no users with old versions
- ❌ **NO backwards compatibility needed** - No migration code required
- ❌ **NO deprecated features** - Remove unused code immediately
- ✅ **DELETE unused code** - If a feature/function is not used, delete it
- ✅ **Clean codebase** - Only include code that is actually executed
- ✅ **Refactor freely** - Breaking changes are acceptable and encouraged

**Rules:**
1. **Never implement migration code** for "old" versions that don't exist
2. **Never keep "backwards compatible" alternatives** - there's nothing to be compatible with
3. **Delete unused functions/classes immediately** - don't keep "just in case"
4. **Refactor aggressively** - optimize for current design, not past decisions
5. **No "legacy" or "deprecated" markers** - if something is old, delete it

**Example:**
- ❌ BAD: "Let's keep both `translate_and_save()` and `translate()` for backwards compatibility"
- ✅ GOOD: "The old `translate_and_save()` is not used anymore, delete it"

## Development Commands

### Setup
```bash
# Install dependencies
uv sync

# Configure providers and API keys
cp settings.yaml.example settings.yaml
# Edit settings.yaml: Add API keys directly in provider configs

# Alternative: Use .env for API keys (optional)
cp .env.example .env
# Edit .env and reference in settings.yaml: api_key: ${OPENAI_API_KEY}
```

### Running
```bash
# Run the application
uv run python -m birkenbihl.main
# or
birkenbihl
```

### Testing
```bash
# Run all tests with coverage
uv run pytest

# Run specific test file
uv run pytest tests/models/translation.py
```

### Linting & Type Checking
```bash
# Ruff (line length: 120 chars)
uv run ruff check .
uv run ruff format .

# Pyright (strict type checking)
uv run pyright
```

## Architecture

### Protocol-Based Design (SOLID Principles)

The codebase uses Protocol-based abstractions for dependency injection and testability:

**Translation Protocol** (`src/birkenbihl/protocols/translation.py`):
- `TranslationProvider`: Defines interface for translation providers
  - `translate()`: Returns both natural and word-by-word translations (Birkenbihl method)
  - `detect_language()`: Auto-detects source language (en, es, de)

**Providers** (`src/birkenbihl/providers/`), pydantic-ai 2.x (`pydantic-ai-slim` with only the extras in use):
- `catalog.py`: the fixed list of supported provider types (`openai`, `anthropic`, `google`,
  `openai-compatible` with `api_url`) and `create_model()`. Provider types are stored in user settings, so
  never derive them from pydantic-ai's model lists (that broke once when pydantic-ai renamed providers).
- `BaseTranslator`: two steps - natural translation by the provider's model, then word alignment per sentence
  by an `IWordAligner` (`protocols/alignment.py`), chosen with `word_aligner` in the settings:
  - `LLMAligner` (`llm`, default): the same model; self-corrects via an output validator that checks the
    Birkenbihl rules and sends concrete problems back (`ModelRetry`, `ALIGNMENT_RETRIES`); still broken → FLAGGED
  - `JevAligner` (`jev`): Jev (TypeSafe, a pydantic-ai decision model, writes no text) gives a probability per
    source/target word pair in one request; `models/alignment.align_by_probability()` distributes the words,
    uncertain columns FLAGGED. Key: `jev_api_key` in settings or `TYPESAFE_API_KEY`
- `PydanticAITranslator`: `BaseTranslator` built from a `ProviderConfig`; `translator_factory(settings)` builds
  them with the configured word aligner (used by the composition roots)
- Tests use pydantic-ai's `FunctionModel` (see `tests/providers/test_base_translator.py`), not mocked agents,
  so validators and retries really run; Jev is scripted with a `DecisionModel` subclass
  (`tests/providers/test_jev_aligner.py`)

### Birkenbihl Method Implementation

The app implements two translation types:
1. **Natural Translation**: Fluent, idiomatic translation
2. **Word-by-Word Translation**: Each word translated individually to reveal language structure

Example:
```
Original:     "Yo te extrañaré"
Natural:      "Ich werde dich vermissen"
Word-by-Word: "Ich dich vermissen-werde"
```
It is important that all word of the `natural` translation are used in the `word-by-word`, each exactly once
(checked on token positions by `models/validation.py`). Every sentence must be translatable: when the natural
translation has fewer words, several source words share one column ("estación de tren" → "Bahnhof", "been
waiting" → "gewartet"); one source word can also get several target words ("extrañaré" → "vermissen-werde").
This many-to-one and one-to-many linking is the point of the decoding: it ties the new language to the mother tongue. See `specs/ALIGNMENT_QUALITY.md` for how wrong AI
alignments are handled.

### Data Models

**Translation Results** (`src/birkenbihl/models/translation.py`):
- Uses Pydantic models for validation and serialization
- **UUIDs for Identity:** All entities use UUIDs for cross-storage compatibility (JSON, DB, Excel)
- Domain models (not tied to specific storage implementation):
  - `WordAlignment`: one column, mapping source tokens (`source_indices`, one or more neighbours) to target
    tokens (`target_indices`) by position, with a `status` (`suggested` from AI, `flagged` for review, `confirmed` by the user). Tokens come from
    `Sentence.source_tokens` / `Sentence.target_tokens` (`tokenize_clean`), so the tokenizer is part of the
    stored data format. Never align by word text: repeated words ("der ... der") must stay distinct.
  - `models/alignment.py`: `align_word_pairs()` turns AI text pairs ("extrañaré" → "vermissen-werde",
    "estación de tren" → "Bahnhof") into positions; anything it cannot match is FLAGGED, never guessed.
    `align_by_probability()` (Jev) joins source words without a target word into the neighbouring column, FLAGGED
  - Editor (`gui/models/grid_state.py`): move target words; join an empty column with a neighbour, split a joined one
  - `Sentence`: Single sentence with source_text, natural_translation, word_alignments[]
    - Each sentence has unique UUID for referencing in UI/storage
  - `Translation`: Root aggregate containing multiple sentences
    - Fields: id, title (optional), source_language, target_language, sentences[]
    - Timestamps: created_at, updated_at
    - Represents complete translation document/session

**ID Strategy:**
- Domain models have UUIDs (not database auto-increment IDs)
- Why: Cross-storage portability - same ID works in JSON files, SQLite, Excel exports
- Storage layer (DAOs) may use additional internal IDs but must preserve domain UUIDs

### Services Layer

Services orchestrate business logic by coordinating protocols/providers:

**TranslationService** (`src/birkenbihl/services/translation_service.py`):
- Coordinates TranslationProvider (AI) + StorageProvider (persistence)
- **All AI calls go through this service.** Views never build translators; they pass the chosen
  `ProviderConfig` in the request and the service builds the translator via its `translator_factory`
  (tests inject a factory with pydantic-ai's `FunctionModel`). Only the composition roots (`gui/main.py`,
  `app.py`, `cli.py`) create translators.
- High-level workflows:
  - `translate()`: Translate text (default translator, or `TranslationRequest.provider`), unsaved
  - `auto_detect_and_translate()`: Detect language (`language_service.detect_language`, langdetect, no AI)
  - `generate_alignment()`: AI word-by-word alignment preview for the editor, nothing saved
  - `save_translation()`, `get_translation()`, `list_all_translations()`, `delete_translation()`
  - `update_sentence_alignment()`: Save an edited alignment after validating the Birkenbihl rules
- Follows dependency injection via Protocol-based constructors
- No business logic in providers - services orchestrate the flow

**AudioService** (`src/birkenbihl/services/audio_service.py`):
- Speaks the original (source language) text for the listening phase and saves it as audio file
- Providers (`protocols/audio.py`, `providers/*_audio_provider.py`):
  - `PiperAudioProvider`: local, free; one voice per language in `VOICES`, downloaded once on first use
  - `ElevenLabsAudioProvider`: cloud via HTTP API (httpx), API key in `Settings.audio`
- Choice per language: ElevenLabs if preferred and it speaks the language, else Piper if it has a voice,
  else ElevenLabs if a key is set, else `AudioError` explaining what to configure
- Generated audio is cached by provider + language + text, so repeated listening never re-synthesizes
- Speech speed 0.7-1.0 (`AudioSettings.speech_speed`, chosen in the audio bar): Piper scales the voice's own
  `length_scale`, ElevenLabs gets `voice_settings.speed`; part of the cache key
- GUI: `gui/widgets/audio_bar.py`, the player bar at the bottom of the main window (play sentence/text, loop,
  tempo presets, save as file behind «⋯»; Space toggles playback)

### GUI (PySide6 Widgets)

`gui/main.py` is the composition root; `gui/views/main_window.py` composes a sidebar (list of translations,
«Neue Übersetzung», «Einstellungen»), one page at a time (`translation_view.py` with VIEW/EDIT, `create_mode_panel.py`,
`settings_view.py`), the player bar and one `Toast` for all notifications (`models/notice.py`; no `QMessageBox`
except for destructive confirmations).

- **Design system** (`gui/styles/`): `tokens.py` holds the spacing/radius/font scale and one light and one dark
  `SchemeColors`; `stylesheet.py` generates the whole QSS from them; `theme.ThemeManager` sets Fusion, the
  `QPalette` and the stylesheet and follows the desktop scheme when `Settings.appearance` is `auto`.
  Widgets never call `setStyleSheet` or hard-code colours: they get a `role` property (`card`, `title`, `muted`,
  `badge`, `primary`, `wordTag`, ...) and change state with `theme.set_state(widget, "state", "flagged")`.
- **Interlinear text**: `widgets/interleaved_grid.py` shows word blocks (source word, decoding beneath) in a
  `FlowLayout` that wraps like a paragraph; the editable variant (`interleaved_grid_editable.py`) uses the same
  flow of `GridColumn`s with an `UnassignedPool`. Tags move by drag&drop or keyboard (←/→ neighbour column,
  Delete → pool); columns show `normal`/`flagged`/`error` states, flagged ones a «prüfen» badge and «✓ Stimmt».
- Tests run headless with `QT_QPA_PLATFORM=offscreen`; they address widgets by attribute, not by stylesheet text.

### Storage Layer

**Storage Protocol** (`src/birkenbihl/protocols/storage.py`):
- `StorageProvider`: Defines CRUD interface for Translation persistence
- Operations: `save()`, `get()`, `list_all()`, `update()`, `delete()`
- All operations use UUIDs for entity identification

**Planned Implementations:**
- `JsonStorageProvider`: File-based storage in `.json` format (Phase 1)
- `SqliteStorageProvider`: SQLite database with SQLModel (Phase 2)
- `ExcelStorageProvider`: Export translations to Excel format (Phase 2)

**DAO Pattern:**
- Storage implementations may use internal DAO models for persistence
- DAOs must map to/from domain models (`Translation`, `Sentence`, `WordAlignment`)
- Domain UUIDs must be preserved across all storage backends

## Code Style Requirements

- **Python Version**: 3.13+
- **Type Hints**: Modern syntax (no `typing` imports for built-in collections)
  - Use `list`, `dict`, `tuple` directly
  - Use `|` for Union types
  - Use `| None` for Optional
- **Line Length**: 120 characters (Ruff)
- **Type Checking**: Standard mode enabled (Pyright)
- **Architecture**: Follow SOLID principles and design patterns

### Clean Code Principles (Uncle Bob)

**Meaningful Names**
- Use intention-revealing names that communicate purpose
- Avoid abbreviations unless universally understood
- Use pronounceable, searchable names
- Classes: Noun phrases (`TranslationProvider`, `AudioService`)
- Functions: Verb phrases (`translate()`, `detect_language()`)
- Avoid mental mapping - be explicit

**Functions**
- Small functions (5-20 lines ideally)
- Do one thing and do it well
- Single level of abstraction per function
- No side effects - function does what name suggests
- Prefer fewer arguments (0-2 ideal, max 3)
- Use exceptions instead of error codes
- Extract try/except blocks into separate functions

**Don't Repeat Yourself (DRY)**
- Extract duplicate logic into reusable functions
- Use protocols for shared interfaces
- Avoid copy-paste programming

**Comments**
- Code should be self-documenting
- Use comments to explain **why**, not **what**
- Docstrings for public APIs only
- Remove commented-out code (use git history)
- Avoid redundant comments that just restate the code

**Error Handling**
- Use exceptions, not return codes
- Provide context with exceptions
- Don't return `None` - raise exceptions or use type-safe optionals
- Write tests for error cases

**Formatting**
- Vertical density: Related code stays together
- Vertical distance: Related concepts close, unrelated concepts separated
- Consistent indentation and spacing
- Group imports: stdlib → third-party → local

**Classes**
- Small and focused (Single Responsibility Principle)
- High cohesion: Methods use instance variables
- Low coupling: Minimal dependencies
- Organize: public methods first, private methods last

### Future Components (Currently Stubbed)

- **UI Layer**: interface (planned)
- **Storage Layer**: SQLite + SQLModel for persistence (planned)

## Project Structure

```
src/birkenbihl/
├── protocols/           # Protocol definitions (interfaces)
│   ├── translation.py   # TranslationProvider protocol
│   ├── storage.py       # StorageProvider protocol
│   └── audio.py         # AudioProvider protocol (Phase 2)
├── providers/           # Protocol implementations
│   └── (translation providers - to be implemented)
├── models/              # Domain models (Pydantic)
│   └── translation.py   # Translation, Sentence, WordAlignment
├── services/            # Business logic orchestration
│   ├── translation_service.py  # Translation + Storage coordination
│   └── audio_service.py        # Audio/TTS (Phase 2 stub)
├── storage/             # Storage implementations (planned)
│   ├── json_storage.py      # JSON file storage
│   ├── sqlite_storage.py    # SQLite + SQLModel
│   └── excel_storage.py     # Excel export
└── main.py              # Application entry point
tests/                   # Test files matching src/ structure
specs/                   # Requirements documentation
```

## Testing Notes

- Use pytest markers: `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.slow`, `@pytest.mark.ui`
- Coverage configured to fail under 80%
- Aligner quality (needs API keys, not part of pytest):
  `uv run python scripts/benchmark_alignment.py --llm claude-haiku-5-5 --jev` on
  `tests/fixtures/alignment_hard_cases.json` (gold data checked by `tests/models/test_alignment_hard_cases.py`)
- Async tests automatically handled with `asyncio_mode = auto`
