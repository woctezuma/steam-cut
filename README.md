# Steam Cut

[![Build status][build-image]][build]
[![Code coverage][codecov-image]][codecov]
[![Code Quality][codacy-image]][codacy]

This repository contains Python code to fetch the number of reviews for Steam and non-Steam purchases.

## Requirements

-   Install Python 3.14 (pinned in `.python-version` and in the CI matrix).
-   Install the required packages:

```bash
pip install -r requirements.txt
```

## Usage

Fetch the top 100 games and write the result to `output.csv`:

```bash
python main.py
```

Query specific app IDs, limit the number of top games, or choose another output file:

```bash
python main.py --app-id 4000 570
python main.py --top 10 --output top_10.csv
```

Show the version, or adjust the verbosity of the retry and rate-limit logs:

```bash
python main.py --version
python main.py --log-level DEBUG
```

## References

-   [A post on ResetERA which goal is to guess Valve's cut](https://www.resetera.com/threads/pc-gaming-era-april-2019-goodbye-uzzy-is-your-new-king.108742/page-22#post-19499658),
-   [A thread on ResetERA, based on this repository](https://www.resetera.com/threads/what-cut-do-valve-actually-take-from-devs-is-it-really-as-high-as-some-people-think-lets-find-out.109435/),
-   [Ars Technica: "Why Valve actually gets less than 30 percent of Steam game sales"](https://arstechnica.com/gaming/2019/04/why-valve-actually-gets-less-than-30-percent-of-steam-game-sales/)

<!-- Definitions -->

[build]: <https://github.com/woctezuma/steam-cut/actions>
[build-image]: <https://github.com/woctezuma/steam-cut/workflows/Python package/badge.svg?branch=master>

[pyup]: <https://pyup.io/repos/github/woctezuma/steam-cut/>
[dependency-image]: <https://pyup.io/repos/github/woctezuma/steam-cut/shield.svg>
[python3-image]: <https://pyup.io/repos/github/woctezuma/steam-cut/python-3-shield.svg>

[codecov]: <https://codecov.io/gh/woctezuma/steam-cut>
[codecov-image]: <https://codecov.io/gh/woctezuma/steam-cut/branch/master/graph/badge.svg>

[codacy]: <https://app.codacy.com/gh/woctezuma/steam-cut>
[codacy-image]: <https://api.codacy.com/project/badge/Grade/a057682969e24d5790ca2e4fa8bfd1b1>
