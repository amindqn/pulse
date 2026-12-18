Use Salam 0.7.6 and SQLite. Keep authorization in backend handlers and escape all rendered data. Add tests for changed behavior. Run make lint test before committing. Never commit secrets, databases or binaries.

Keep the entry point small. Use relative include paths, export only cross-module functions, and place feature logic in apps/backend/features or apps/frontend/features. Run make format after moving Salam files.
