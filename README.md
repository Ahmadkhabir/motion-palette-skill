# Motion Palette V6

Created by [Ahmad Abd Elkhabir](https://github.com/Ahmadkhabir) · [MIT License](LICENSE)

Turn a social post into an original motion storyboard using the active company's approved colors. The agent chooses a visual action, card structure and pacing for each message. The included renderer exports a vertical video, cover and timed scene plan.

## V6 editorial workflow

[Build the next brief](v6/README.md) for YouTube, Instagram, Facebook, TikTok, LinkedIn, X or Threads. Compare five openings with past results from the same account and format. Add a timed highlight, comparison or sequential reveal to a V5 composition. The bundled YouTube guides and tools are adapted from [Jake Schincariol](https://github.com/Jakeschincariol/youtube-agent-skill) under the [MIT license](v6/youtube/LICENSE). All demo data is synthetic. Analytics and publishing connections belong to the host.

## HyperFrames rendering

[Run the V5 Arabic demo](v5/README.md) to animate a chart against speech cues, apply the active brand palette and add optional sound effects. V5 accepts custom HTML compositions and checks narration before delivery. Existing V4 jobs still use the original commands below.

## V4 quick start

1. Download this repository and name the extracted directory `motion-palette-skill`.
2. Add the directory to your agent's skills folder, keeping [SKILL.md](SKILL.md), references and scripts together.
3. Give the host read access to the active company's approved brand profile. Map its palette to background, primary, ink, highlight and card. The skill also handles smaller palettes.
4. Follow the [render guide](RENDER.md) to run the [Arabic script](examples/brief.json) or the [English timeline](examples/timed.json).

V4 pairs 100 editorial cards with 11 reusable visual modes. It selects per scene, accepts narration cues, switches brand surfaces, and stores the five latest export patterns locally per brand. The agent can override the automatic draft. External effects are optional.

The package includes design recipes, a local selector, animation helpers and an optional effects adapter. The host supplies account authorization, brand lookup, storage and rendering. Keep real customer records and credentials outside this repository.

## How it works

A tutorial might turn one message into checklist items. A service announcement could move the same message through a routing diagram. A report can group messages into a chart if verified counts exist. The skill covers twelve post types, Arabic and English typography, contrast checks and silent playback review.

## Contributing

Submit a pull request with an anonymized brief and the visual decision it improves. Test a two-color palette, a missing brand and a right-to-left headline. Keep examples free of client assets.

The license covers these files. Brand assets and media supplied by users remain subject to their own rights.

## Choose a card

[Browse 100 cards in 20 categories](references/index.md). Each card describes the input, visual action and final hold. The agent checks fit and applies the active brand palette. Card IDs remain compatible with earlier selections. The current recipes and motion helpers replace the previous versions. Read the index directly or run from the extracted directory with Node 18+.

```sh
node scripts/select.mjs "وكيل ذكاء اصطناعي"
node scripts/select.mjs "podcast clip" "kinetic-captions,creator-reels-dark"
node scripts/test.mjs
```

## Optional effects

The host can supply an approved client implementing listTools and callTool. Pass it to [requestEffect](scripts/effects.mjs) with a plan containing needed, approved and toolName, plus a buildArgs callback that validates inputs against the discovered schema. Inspect results before use. If no service is connected, keep animation local. The tests use a mock client.

The [motion helpers](scripts/motion.mjs) provide span(time,start,end), ease(progress), spring(elapsedSeconds) and keys(time,points) for numeric [seconds,value] pairs. For custom shots you may also use a host renderer.
