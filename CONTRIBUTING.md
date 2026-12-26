# Contributing

Thanks for helping improve CK3 Character & CoA Manager.

## Reporting a bug or asking for a feature

1. Search [existing issues](https://github.com/Alfarojo25/CK3-Character-App/issues) first.
2. Open a new issue with the bug or feature template.
3. For bugs, include your Windows or Linux version, the app version, and the steps to reproduce. Attach the `log/log.txt` file if it helps, after removing any personal data.

## Sending a change

1. Fork the repository and create a branch from `main`.
2. Set up a virtual environment and install the dependencies (see README, "Run from Source").
3. Make your change and keep it focused on one topic.
4. Check that the code compiles and the data tests pass:

   ```bash
   python -m compileall -q src
   python -m pytest   # if tests are available
   ```

5. Add a line to `CHANGELOG.md` under "Unreleased".
6. Open a pull request using the template.

## Translations

Language files are in `locales/`. Every key must exist in `en.json` and in the other 11 languages. Keep the placeholders (for example `{name}`) unchanged.

## Code style

- Python 3.12+, UTF-8 files.
- No emojis in the code, UI or documentation.
- Do not commit personal data: databases, `config.json`, logs or exported characters.

By contributing you agree that your work is released under the project license (MIT).
