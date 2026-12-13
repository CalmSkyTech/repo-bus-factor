# repo-bus-factor

A knowledge-silo analyzer for git repositories. Parses `git log --numstat`
to answer four questions:

- **Knowledge concentration** — for each file (or directory), what share of
  the changed lines came from a single author?
- **Bus factor** — how many people would need to disappear before more than
  half the codebase's history has no remaining "owner"?
- **Vacation test** — which files/directories are owned (≥80% of lines) by a
  single person right now?
- **Review bottlenecks** — which author single-handedly owns the most
  at-risk files/directories — the person whose review everyone is waiting on,
  even when no single file looks alarming on its own.

File renames are resolved automatically, so a file's full history counts
toward its current name instead of splitting across every name it's had.

Output is a set of `rich` terminal tables, sized to be screenshot-friendly,
or exportable as markdown/HTML for READMEs, issues, and launch posts.

## Status

v0.1. Git-log parsing (with rename resolution), per-file/per-dir
aggregation, bus factor, vacation-test, and review-bottleneck reports all
work end to end, with markdown/HTML export.

## Install

```console
$ python3 -m venv .venv
$ .venv/bin/pip install -e .
Successfully installed repo-bus-factor-0.1.0
```

## Usage

```bash
repo-bus-factor /path/to/a/git/repo
repo-bus-factor /path/to/a/git/repo --by dir --coverage 0.5 --risk-threshold 0.8
repo-bus-factor /path/to/a/git/repo --since 2026-01-01 --limit 20
repo-bus-factor /path/to/a/git/repo --format markdown --output report.md
repo-bus-factor /path/to/a/git/repo --format html --output report.html
```

| Flag | Default | Meaning |
|------|---------|---------|
| `--by` | `file` | Aggregation scope: `file` or `dir` |
| `--coverage` | `0.5` | Share of all changed lines the bus factor must cover |
| `--risk-threshold` | `0.8` | Single-author share that counts as vacation-test risk |
| `--since` / `--until` | — | Restrict to a commit date range |
| `--limit` | `15` | Max rows per table |
| `--format` | `table` | Output format: `table`, `markdown`, or `html` |
| `--output` | — | Write markdown/html to this file instead of stdout |

### Sample output

Running it on a small sample repo (`acme-billing`, three fictional contributors) with `--format table`, the default:

```console
$ repo-bus-factor ./acme-billing --limit 5
╭─────────────────────── repo-bus-factor — acme-billing ───────────────────────╮
│ 6 files analyzed                                                             │
│ Bus factor: 2 (people needed to cover 50% of all changed lines)              │
╰──────────────────────────────────────────────────────────────────────────────╯
            Top 5 files by knowledge concentration             
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━━━━━━━━┓
┃ File               ┃ Top author  ┃ Share ┃ Bus factor (50%) ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━━━━━━━━┩
│ billing/invoice.py │ Sam Okafor  │  100% │                1 │
│ billing/tax.py     │ Sam Okafor  │  100% │                1 │
│ api/server.py      │ Alex Rivera │  100% │                1 │
│ api/auth.py        │ Alex Rivera │  100% │                1 │
│ web/app.js         │ Priya Nair  │   79% │                1 │
└────────────────────┴─────────────┴───────┴──────────────────┘
         Vacation Test — single-owner files at risk         
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━┓
┃ File               ┃ Owner       ┃ Concentration ┃ Lines ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━┩
│ billing/invoice.py │ Sam Okafor  │          100% │   190 │
│ billing/tax.py     │ Sam Okafor  │          100% │   120 │
│ api/server.py      │ Alex Rivera │          100% │   160 │
│ api/auth.py        │ Alex Rivera │          100% │    40 │
└────────────────────┴─────────────┴───────────────┴───────┘
     Review Bottlenecks — who most at-risk scopes route through      
┏━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Author      ┃ At-risk scopes ┃ Sample scopes                      ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Sam Okafor  │              2 │ billing/invoice.py, billing/tax.py │
│ Alex Rivera │              2 │ api/server.py, api/auth.py         │
└─────────────┴────────────────┴────────────────────────────────────┘
```

The same run as `--format markdown`, for pasting into an issue, README, or launch post:

```console
$ repo-bus-factor ./acme-billing --limit 3 --format markdown
# repo-bus-factor — acme-billing

**6** files analyzed — **Bus factor: 2** (people needed to cover 50% of all changed lines)

## Top 3 files by knowledge concentration

| File | Top author | Share | Bus factor (50%) |
|---|---|---|---|
| billing/invoice.py | Sam Okafor | 100% | 1 |
| billing/tax.py | Sam Okafor | 100% | 1 |
| api/server.py | Alex Rivera | 100% | 1 |

## Vacation Test — single-owner files at risk

| File | Owner | Concentration | Lines |
|---|---|---|---|
| billing/invoice.py | Sam Okafor | 100% | 190 |
| billing/tax.py | Sam Okafor | 100% | 120 |
| api/server.py | Alex Rivera | 100% | 160 |

## Review Bottlenecks — who most at-risk scopes route through

| Author | At-risk scopes | Sample scopes |
|---|---|---|
| Sam Okafor | 2 | billing/invoice.py, billing/tax.py |
| Alex Rivera | 2 | api/server.py, api/auth.py |
```

## Development

```bash
.venv/bin/pip install -e . pytest
.venv/bin/python -m pytest tests/ -q
```

## License

MIT
