<p align="center">
  <img src="identidade_visual/logo.png" width="120" alt="Marketron">
</p>

<h1 align="center">MARKETRON</h1>
<p align="center"><strong>Your brand in motion</strong><br>
Multi-engine marketing automation studio — local, no AI, no subscription.</p>

---

Marketron is a desktop program that organizes, produces, schedules, assists publishing and
measures the promotion of your products with **classic algorithms**: rules, statistics,
combinatorial text models, procedural graphic composition and local automation. No engine calls
artificial intelligence, a mandatory cloud or a paid service.

You register products and goals; the system researches trends in your own historical series,
builds campaigns, writes copy, draws banners and carousels, renders videos with FFmpeg, audits
SEO, distributes the schedule, compares formats with a statistical A/B test and corrects what is
underperforming.

## Screenshots

| Dashboard | Engines |
| --- | --- |
| ![Dashboard](documentos/capturas/painel.png) | ![Engines](documentos/capturas/motores.png) |

## Engines

| Engine | Responsibility |
| --- | --- |
| M01 Radar | Market and trend research over the historical series. |
| M02 Competition | Pricing and positioning against registered competitors. |
| M03 Strategy | Campaign plan by rules and historical CTR. |
| M04 Copywriter | Combinatorial copy with anti-repetition checks. |
| M05 Designer | Procedural banners, carousels, stories and SVG (Pillow). |
| M06 Videomaker | Storyboard, frames and MP4 video (optional FFmpeg). |
| M07 Social | Channel panel, quotas and per-platform limits. |
| M08 Schedule | Best day and hour per channel, minimum interval. |
| M09 Publisher | Assisted publishing packages per platform. |
| M10 SEO | Technical audit, TF-IDF keywords, sitemap and robots. |
| M11 Advertising | Paid-media simulator with real-spend blocking. |
| M12 Email | Newsletter only for consented contacts. |
| M13 CRM | Leads, stages and follow-up scoring. |
| M14 Funnel | Stage conversion rates and bottleneck detection. |
| M15 A/B Lab | Two-proportion z-test, p-value and winner. |
| M16 Statistics | Reports and performance chart by channel. |
| M17 Optimizer | Cuts low performers, prioritizes winners. |
| M18 Finance | Costs, revenue, monthly cap and cost per conversion. |
| M19 Watchdog | Mentions, lexicon sentiment and alerts. |
| M20 Storefront | Product pages ready to publish. |
| M21 GitHub Marketing | Campaigns from real repository releases. |
| M22 Orchestrator | Pipeline coordinating every engine. |

## Running

Requires **Python 3.10+**, **Pillow** for graphics and, optionally, **FFmpeg** for video. The
native window uses **pywebview** when available; otherwise the app opens in an Edge/Chrome app
window with no tabs and no address bar.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
.venv/bin/python run_marketron.py              # Windows: .venv\Scripts\python
python run_marketron.py --autoteste            # API + 22 engines self-check
```

## Tests

```bash
python -m unittest discover -s testes -v
```

## Costs and limits

- Mandatory external spend target: **R$ 0.00** (about $0). Paid actions are blocked by default.
- External publishing depends on official APIs and each platform's rules; Marketron assembles
  the package and leaves the confirmation to you.
- Simulation numbers are not a promise of commercial results.
- AI-free production is limited to the models, rules and materials you register — that is what
  makes it predictable and auditable.

## License

MIT — see [LICENSE](LICENSE). Author: Douglas Corrêa Cavasso.
