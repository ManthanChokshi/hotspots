# Hotspots

Find the files in a git repo that change the most, and the ones that always change together.

```
python3 hotspots.py path/to/repo --days 180
```

You get a short list in the terminal and one page, `hotspots.html`. It needs Python 3.9 or newer and git, nothing else.
It only reads `git log`: no code from the repo runs, and nothing leaves your machine.

- **Hottest files**: recent changes count more than old ones, and commits that start a word with fix, bug, hotfix or revert count double.
- **Change together**: pairs that share at least 3 commits and 60% of the quieter file's commits.

It counts changes. It can't tell you that a file is bad, only that people keep coming back to it.

## Goes well with

[Atlas](https://github.com/papapitufo/atlas) by Robi Moller (MIT) draws a codebase as boxes you open. Hotspots is a separate
tool with its own code, made after trying Atlas: Atlas shows where things are, Hotspots shows what to look at first.

Tests: `python3 -m unittest discover -s test`
