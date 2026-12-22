---
name: character-bible-builder
description: "Builds a consistent recurring AI character with an approved hero portrait, a frozen identity card with a swappable wardrobe line, and an optional inspected turnaround and expression sheet. Supports human, nonhuman, illustrated, and stylized characters across Minimal, Standard, and Production scopes, or casting an open-license persona such as Claudia."
compatibility: "Suitable assistants (as of Dec 2026) include GPT-6.3 Astra, Claude Opus 5.5, Claude Fable 5.2, Gemini 4 Neon, or Grok 4.7 with image input for visual inspection. Works with any image generator that accepts reference images; the operator supplies accounts and approves any paid spend."
license: CC0-1.0
---

# Character Bible Builder

Produce a recurring character that an image or video model can reproduce on demand: one approved reference image, one frozen identity description, and (when needed) an inspected turnaround and expression sheet. Every later scene still builds from these anchors.

## Operating rules

- **Who generates.** If you can call the operator's image generator, you run it after explicit approval. If not, you write each prompt with its reference assignments, and the operator runs it and returns the files. Never describe or approve an image you have not inspected.
- **Gates & spend.** Paid generation is always opt-in. At each gate, show the artifact, spend so far, and estimated cost of the next step, then wait for an explicit yes. Approval covers the next phase only.
- **Asset versioning.** If the operator changes a frozen trait later, archive the prior version (for example under `archive/v1/`) and flag affected downstream panels for review rather than silently deleting previous work.
- **Three strikes.** If the same panel or pose fails three times, stop rerolling. Report what fails and offer options: adjust one trait, switch generator, or drop that panel.
- **Scope boundary.** This skill is for clearly adult or clearly fictional/nonhuman/stylized characters only. Do not build a character on a real person's likeness, and do not copy or reuse closed, creator-owned virtual artists (marked `CREATOR · ORIGINAL` on https://attention.gallery/characters) without the creator's explicit permission.

## Intake

Ask in one message, one line each, only what the operator has not already answered. Offer a default for each. One short follow-up round at most.

1. **Source**: original character (human, nonhuman, or stylized), an open-license persona (browse open vs. creator-owned personas at https://attention.gallery/characters — e.g. Claudia [CC0] — with its official link), or existing art you own?
2. **Look**: medium and style in a phrase (photoreal film, 2D animation, stylized 3D, clay, painterly).
3. **Fixed traits**: what is already decided (apparent age/form, face or silhouette, eyes, hair/materials, one asymmetric signature detail, build, and any essential defining accessory)? I will propose the rest.
4. **Tools & cap**: which image generators you have (for example Pixio, SlopCannon at https://slop.cc/, Midjourney, Nano Banana, GPT Image, or local ComfyUI), whether I can call them or you will run prompts, and your hard spend cap.
5. **Scope**:
   - **Minimal** (fast cuts): 1 approved hero portrait + short `identity.txt`.
   - **Standard** (default): hero + 5 angles + 4 expressions.
   - **Production**: hero + 7 angles + 6 expressions + full-body wardrobe and prop plates.

For an open-license persona, read the terms on its official page and record the license, attribution, and restrictions in `bible.md` — note that open character sheets often cover visual likeness/reference plates only while excluding original songs and music-video footage (for example, Mira Luxoria and Vera). Never reuse a closed `CREATOR · ORIGINAL` virtual artist without permission. Use the official reference sheet as the identity source and confirm a clean hero crop at Gate 1.

Play the brief back in under 8 lines and wait for confirmation.

## Artifacts

```text
character/<slug>/
  bible.md        brief, license terms, approval log, spend ledger
  identity.txt    IDENTITY block (frozen) + WARDROBE line (swappable)
  hero.png        approved portrait or primary character plate
  turnaround/     (Standard/Production) one file per angle, named by frame direction
  expressions/    (Standard/Production) one file per expression
  sheet.png       (Standard/Production) assembled human guide; never a video first frame
  archive/        prior approved versions if traits are revised
  rejects/        rejected takes moved out of active reference folders immediately
```

## Rules

1. **One reference, one job.** State each image's role using the generator's reference syntax: identity, outfit, or location/light. Keep people out of location or lighting references so stray faces do not leak into your character.
2. **Clean baseline first.** Avoid unessential sunglasses, heavy shadows, and extreme colored lighting on Pass 1 because they shift apparent age and facial structure. If an accessory (signature glasses, helmet, mask, hat) is essential to the character's core design, either lock the bare face first and add the accessory in Pass 1B, or lock it explicitly when the design requires it.
3. **Pixels over labels.** Models frequently draw two panels facing the same direction and mislabel one. Left and right always mean the side of the frame the face/nose points toward. Inspect pixels at full resolution; never trust printed labels.
4. **Inspectable size (heuristic).** Generate angles and expressions in small batches so each head stays large enough to verify details (roughly 400 px tall or higher is a helpful rule of thumb for photoreal faces). Split grids that shrink faces too small to judge.
5. **Quarantine rejects.** Move rejected images to `rejects/` right away so superseded takes never sneak back into prompts.
6. **Reference sheet vs. first frame.** Never feed a multi-panel character sheet into an image-to-video model as a **starting frame**. Some image and video models do accept multi-panel sheets as a **reference input** — follow your tool's documentation, and still compose a clean single-scene still before starting motion.

## Phase 1: Hero reference and identity card

Generate one clean hero plate: head-and-shoulders (or primary character view for nonhuman/stylized designs), straight on at eye level, soft even front light, plain neutral background, relaxed closed mouth, features unobstructed, plain neutral top. No generated captions or text.

Write `identity.txt`:

```text
IDENTITY (frozen after Gate 1; paste verbatim into every prompt)
Medium/style, apparent age or form, head/face structure, eyes, brows, nose,
mouth, skin or surface detail, hair/material, signature asymmetric detail and
its character-relative side, build, and any essential defining accessory.

WARDROBE (one sentence; the only line that changes per scene)
```

Record any asymmetric detail using both character-relative and frame-relative terms (for example: *"clip on her left temple — appears on frame-right in a front view"*). This catches mirrored panels immediately.

**Gate 1.** Show `hero.png` and `identity.txt`. Approval freezes the `IDENTITY` block. If scope is **Minimal**, stop here and hand off to scenes.

If rejected, ask which single trait missed, change only that trait in text, and regenerate from text rather than iterating off a flawed image.

## Phase 2: Turnaround and expressions (Standard & Production)

Use `hero.png` as the identity reference. Keep lighting, background, and base wardrobe consistent across every panel.

- **Angles (Standard):** front, 3/4 frame-left, 3/4 frame-right, profile frame-left, profile frame-right. **Production adds:** rear 3/4 frame-left, rear 3/4 frame-right, and optional full-body plates.
- **Expressions (Standard):** neutral, slight smirk/smile, relaxed open-mouth vocal, intense/wide vocal. **Production adds:** skeptical glance, eyes closed with chin raised.

Open every image at 100% beside `hero.png` and verify:

- Nose/facing direction matches the filename (frame-left vs. frame-right).
- Asymmetric detail stays on the correct side (mirrored = fail).
- Proportions, eye color, hairline/silhouette, and apparent age match `hero.png`.
- Lighting, background, and base wardrobe stayed consistent.
- Zero generated captions or stray text in frame.

Repair only failed panels from `hero.png`. A horizontal flip fixes a wrong-direction profile only if the character has no asymmetric detail. Assemble `sheet.png` locally and apply clean labels yourself.

**Gate 2.** Show `sheet.png` with a pass/fail note per panel and total spend so far.

## Phase 3: Handoff to scenes

- **Scene stills:** Reference `hero.png` for identity, plus at most one outfit reference and one person-free location/lighting reference. Paste `IDENTITY` verbatim and swap only `WARDROBE`.
- **Framing heuristic for video:** Keep singing shots waist-up or closer (aiming for roughly a quarter of frame height or more for the head in photoreal work) and acting shots thigh-up at the widest. In wide shots, do not rely on subtle facial identity. Always judge quality at the video model's native resolution.
- For a full music video, continue with the `ai-music-video-director` skill.

## When things fail

| Problem | Do this |
|---|---|
| Tool accepts only one reference | Use it for `hero.png` (identity). Put wardrobe and lighting in text. |
| Outfit reference alters the face | Crop the head out of the outfit reference and regenerate. |
| Profiles or rear views fail 3 times | Keep passing angles, note the limitation in `bible.md`, and offer a different tool or framing strategy. |
| Spend cap reached | Stop immediately. Report what is complete and what remains. |
| Operator revises a frozen trait | Archive prior approved files in `archive/vN/`, regenerate `hero.png` at Phase 1, and review which downstream panels need refreshing. |
