# Deep Cut

A daily arcade game of rare movie, TV and game answers. Everyone gets the same seven
prompts each day (reset at midnight UTC), with 25 seconds per prompt. The fewer players
who give your answer, the more points you score and the more tickets the machine prints.

## Run it

Needs Node.js 22.13 or newer. There are no packages to install.

```
npm start          # http://localhost:3000
npm test           # answer matching, rarity and daily-set tests
```

Settings, from the environment:

| Variable  | Default               | What it does                    |
|-----------|-----------------------|---------------------------------|
| `PORT`    | `3000`                | Port to listen on               |
| `DB_PATH` | `data/deepcut.sqlite` | SQLite file for picks and scores |

## How it works

- `server.js` serves `public/` and the game API. It picks the daily prompts, starts and
  times each round on the server, checks answers, and stores every pick in SQLite.
- `lib/game.js` has the rules: autocorrecting answer matching, rarity tiers and the
  seeded daily shuffle.
- `data/prompts.json` holds the prompts and every accepted answer, each with a researched
  estimate of how common it is, plus alternative spellings.
- `public/` is the site: arcade cabinet, ticket printer, sounds, summary and leaderboard.

### Rarity

Each answer starts from its researched estimate, counted as if 500 players had already
answered. Real picks are added on top, so at launch the estimates decide, and as players
arrive their choices take over. An answer that many people pick becomes less rare. A
player's own pick never counts against them.

### Adding prompts

Add an entry to `data/prompts.json`:

```json
{ "id": "heist-movies", "cat": "Movies", "q": "Name a heist movie",
  "answers": [["Ocean's Eleven", 400, ["Oceans 11"]], ["Rififi", 2]] }
```

The number is the relative estimate of how often players would give that answer. Keep
answers complete so correct guesses aren't rejected.

## Deploying

The server needs a host that keeps files between restarts, because rarity and the
leaderboard live in the SQLite file. Any Node host with a persistent disk works, for
example a small VPS, Fly.io with a volume, or Render with a disk. Point `DB_PATH` at the
persistent disk and run `npm start`.
