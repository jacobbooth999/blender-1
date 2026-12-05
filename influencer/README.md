# Elin: 3D model for an AI influencer

A realistic blonde woman in her mid-20s, built procedurally in Blender 5.3 on top of
MakeHuman's base body (through the MPFB2 add-on). Everything is a script, so you can change
her and rebuild her the same way every time.

> She's a synthetic person. Label the account and posts as AI-generated (Instagram, TikTok
> and YouTube all require it for realistic AI people, and so do advertising rules such as the
> FTC's). Don't use her to impersonate a real person.

## What you get

| | |
|---|---|
| `out/elin_full.blend` | The full scene: rigged body, skin, eyes, hair, brows, lashes, clothes, lights and 3 cameras |
| `out/full_*.png` | Renders: portrait (front and three-quarter) and full body |
| `build.py` | Body and face shape: MPFB macros plus about 40 face/body shape targets, including small left/right differences |
| `materials.py` | Skin shader: light scattering under the skin, pores, mottled colour, freckles, flushed cheeks and nose, lips, lash line, nails, scalp tint; iris colour |
| `pose.py` | Relaxed standing pose on the MakeHuman default rig (arms down, slight weight shift) |
| `clothes.py` | Cropped ribbed knit tank and high-waisted straight jeans, cut from the body, skinned to the rig, with the skin hidden underneath |
| `hair.py` | Groom: about 80k strands combed from a side part, collision with the body, waves, tip clumping, frizz, flyaways, dark roots to golden-blonde lengths; plus brows and lashes |
| `lookdev.py` | Studio lighting, backdrop, cameras, render settings |

The hair, brows and lashes are parented to the `head` bone. Pose the rig in Blender and they follow.

## Rebuild

```bash
./setup.sh                      # bpy 5.3 (Python 3.13), MPFB2 (pinned), MakeHuman eyes -> .deps/
.deps/venv/bin/python build.py --stage full --samples 96 --res 1000          # ~30 min on 4 CPUs
.deps/venv/bin/python build.py --stage clay --shots front,threeq --samples 32  # quick shape check
HAIR_COUNT=20000 .deps/venv/bin/python build.py --samples 32 --res 600         # fast preview
```

## Where to change her

- **Face and body:** `macros` and `DETAILS` in `build.py`. Target names are the files in
  MPFB's `data/targets/<folder>/` (for example `nose/nose-point-up`). Weights run from 0 to 1.
- **Hair:** colour is set by the `hair_material("Elin_Hair", root_melanin, length_melanin, redness)` call.
  Length is `L_` in the guide loop, part position is `PART_X`, and waves are set in the `add_waves(...)` call.
- **Eyes:** `IrisMajorColor` and `IrisMinorColor` in `materials.py`.
- **Outfit:** the `tex_mat(...)` colours and the hem, neckline and waist heights in `clothes.py`.

## Honest limits / next steps for realism

- The skin is procedural. To get photo-real, swap in a scanned skin texture set (albedo,
  roughness, normal) on the `Elin_Skin` material.
- MakeHuman's base mesh is mid-resolution. For close-ups, sculpt extra detail or apply
  displacement maps.
- She can't change expression yet. To add expressions, load MPFB face expressions or sculpt shape keys.
- For an influencer feed you would usually render many poses, outfits and backgrounds from this
  file, or use the renders as consistent reference images for an image model.
