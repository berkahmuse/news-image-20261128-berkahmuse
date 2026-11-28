# The World in One Day — 28 November 2026

[![make.fun](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/c/news-image-20261128)

Entry for the [make.fun bounty "Sum up 28 November's world news in one image"](https://make.fun/c/news-image-20261128) — $100 prize pool, top 50 entries win. Built by [@berkahmuse](https://github.com/berkahmuse).

## The image

A one-page newspaper front page that sums up Saturday 28 November 2026 in
world news — six stories that defined the day, from Kabul to Taipei:

1. **Afghanistan** — blast beside a school in Kunar kills 7 pupils, ~100 hurt
2. **Ukraine–Russia** — record drone night; Moscow claims 1,246 drones downed
3. **Saudi Arabia** — Houthi cruise missile over Riyadh intercepted
4. **Australia** — Liberals win Victoria in a landslide after 12 years of Labor
5. **Taiwan** — local elections and a nuclear referendum under Chinese pressure
6. **Kenya** — cult leader Paul Mackenzie guilty over 123 Shakahola deaths

Plus a markets strip (S&P 500 +1.6%, Brent $90.84) and the day's other news:
Gaza, Spain's snap vote, Germany's record budget, Peru's helicopter crash.

## How it works

`main.py` (Python 3.13, standard library only) draws the whole front page
itself — a built-in 5x7 bitmap font, a small vector canvas, and a hand-rolled
PNG encoder — and writes it to `/output/entry.png`:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

No network, no fonts on disk, no timestamps: two runs write byte-identical
output (1024x1024 PNG, ~22 KB).

## License

MIT — see [LICENSE](LICENSE).
