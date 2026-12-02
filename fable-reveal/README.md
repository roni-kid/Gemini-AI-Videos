# Fable 5.2 — Product Reveal (Remotion)

1920×1080 · 30fps · 12s · TypeScript. Uses only `spring()` / `interpolate()`; font is JetBrains Mono via `@remotion/google-fonts`; no external assets.

## Commands

```bash
npm install
npm run dev       # Remotion Studio preview
npm run render    # npx remotion render src/index.ts FableReveal out/reveal.mp4
```

## Config

Everything you can customize is in `src/config.ts` → `revealConfig`:

```ts
{ title: "FABLE", version: "5.2", tagline: "Stories, re-engineered.", accentColor: "#7C5CFF" }
```

You can override props at render time without touching code:

```bash
npx remotion render src/index.ts FableReveal out/reveal.mp4 --props='{"accentColor":"#00E5A0"}'
```

The title auto-fits if it's long (monospace makes the layout deterministic).

## Scenes (`<Sequence>`s in `src/FableReveal.tsx`)

| Time | Scene | File |
|---|---|---|
| 0–3s | Line draws across center, 80 particles drift in and get absorbed | `scenes/LineScene.tsx` |
| 3–6s | Line splits; title rises letter-by-letter (staggered spring, blur 8→0, glow) | `scenes/TitleScene.tsx` |
| 6–9s | Version springs in with overshoot; 4-frame RGB-split flash + shockwave on impact | `scenes/VersionScene.tsx` |
| 9–12s | Slow zoom out, grid pulse rings, tagline fades in, fade to black | `scenes/OutroScene.tsx` |
