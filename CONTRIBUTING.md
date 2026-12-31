# Contributing

Bug reports and pull requests are welcome.

- Run the tests with `python3 -m unittest discover -s tests -t .`. They use made-up data and
  do not need Photos or osxphotos.
- Anything that talks to Photos (reading the library, exporting, deleting, renaming) cannot be
  tested automatically. If you change it, say in the pull request how you tried it by hand, and
  on which macOS version.
- Keep changes small, and add a test for new rules.
- Never include real photos, album names or file paths in issues or tests.
