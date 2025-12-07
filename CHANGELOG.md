# Changelog

All notable changes to DST Statistik Agent will be documented in this file.

---

## [1.1.0] - 2025-12-07 ~21:30

### Added
- **API Tests**: New stress test cases in `api-tests.http`
  - Test 6: "Hvor mange giraffer bor der i Silkeborg?" (forces max searches)
  - Test 7: Musician salary question
  - Test 8: Streaming stress test
- **URL Routes**: Added `/agents/statbank` route to serve frontend
- **Header**: Added "Formål" and "Teknologi" sections to index.html

### Changed
- **Agent Logic** (`agent.py`): Claude now formulates its own response when max searches reached
  - Instead of hardcoded messages, sends `max_searches_reached` status to Claude
  - Claude gets a final chance to respond at max iterations
- **System Prompt** (`config.py`): Improved "give up" behavior
  - Instructions to end with friendly invitation to try again
  - Use emojis to appear approachable 😊
  - Example phrases like "Måske findes det under et andet navn? 🤔"
- **Replit Config**: Added `modules = ["python-3.11"]` to fix postgresql error

### Removed
- Hardcoded `no_result` and `max_iterations` messages from `MESSAGES` dict

---

## [1.0.0] - 2025-12-06

### Added
- Initial release of DST Statistik Agent
- FastAPI backend with streaming SSE support
- Claude Sonnet 4.5 integration via Anthropic API
- Three tools: `soeg_tabeller`, `hent_tabel_info`, `hent_data`
- Local table cache (2,228 tables from Danmarks Statistik)
- Frontend with markdown rendering
- Session-based conversation history (max 10 exchanges)
- History page to view past queries
- Replit deployment configuration

### Features
- Natural language queries about Danish statistics
- Real-time tool call visualization ("Tænker..." steps)
- Source citations with table IDs
- "Kort sagt" summary format
- Random "nothing found" messages for human feel
