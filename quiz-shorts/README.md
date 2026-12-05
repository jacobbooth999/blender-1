# Would-you-rather quiz shorts

Red/blue split "Would you rather" videos (1080x1920, 30 fps): two illustrated options, voiceover,
3-2-1 countdown, then the vote percentages (winner in green). Music and SFX are synthesized.

## Make a video
```bash
pip install piper-tts
mkdir -p build/voice && cd build/voice
for f in en_US-ryan-high.onnx en_US-ryan-high.onnx.json; do
  curl -L -O https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/$f; done
cd ../..
node cards.mjs build/cards        # option pictures (emoji scenes)
python3 build.py jobs             # -> out/jobs.mp4  (~1 min to render)
```

## New episode
Copy `jobs/` to e.g. `superpowers/`, edit `content.json` (labels, spoken lines, card names, percentages;
`"pct": null` makes a joke round with no countdown, like "like this video"), add any new card
scenes to `cards.mjs`, then `python3 build.py superpowers`.
