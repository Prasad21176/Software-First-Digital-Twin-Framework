# Unity digital-twin visualisation (Level 2)

UNTESTED in this build environment (no Unity editor available) — verify in your Unity version.
`linearDamping` / `linearVelocity` are Unity 6 API names; on Unity 2022/2023 use `drag` / `velocity`.

1. Unity Hub → New project → 3D (Core) template (Unity 6 LTS recommended).
2. Copy `Assets/Scripts/*` and `Assets/StreamingAssets/twin.json` into the project's `Assets/`.
3. Build a simple tract: 4 pairs of empty GameObjects (segment start/end) along curved tubes; add a capsule.
4. Add `TwinPlayback` to an empty object; assign capsule + start/end transforms. Press Play.
5. Regenerate data any time:  `python scripts/export_twin_json.py --meal high_fat_meal --seed 3`
6. WebGL: File → Build Settings → WebGL → Build into `dashboard/public/unity/`, then set
   `VITE_UNITY_URL=/unity/index.html` in `dashboard/.env` — the Digital Twin tab embeds it in an iframe.
