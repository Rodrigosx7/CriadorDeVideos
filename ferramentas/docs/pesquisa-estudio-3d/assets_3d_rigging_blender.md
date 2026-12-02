# 3D assets, rigging/animation, Blender add-ons and Blender MCP for a script-driven Blender 5.2 LTS video pipeline (Windows 11, AMD RX 6600)

Research date: 2026-11-25. Several vendor pages (blender.org manual/requirements, tripo3d.ai) returned HTTP 403 to automated fetch; where a fact comes from a secondary source or from general knowledge rather than a fetched page, it is marked as such. Prices shown in BRL by Meshy were geo-localized.

## 1. Free 3D asset libraries and commercial-use licensing

### Takeaway
Poly Haven (CC0, scriptable API) and Kenney (CC0) are the safest "no strings" sources; Quaternius is free for commercial use but some kits are now under its own QAL license (no direct reselling). BlenderKit free assets are commercial-OK but only through its add-on; Sketchfab is per-model (filter to CC0/CC-BY, avoid NC). For household appliances specifically, none of the CC0 libraries is deep, so the mascot's machines will likely be modeled procedurally in Python or generated with AI.

### Cited Findings
- Poly Haven: all assets (HDRIs, textures, models) are CC0; "You do not need to give credit"; any purpose including commercial; redistribution allowed even inside sold products. Logos, renders and site text are NOT CC0 — [Poly Haven license](https://polyhaven.com/license)
- Poly Haven ToS section 3.2 prohibits "web scraping or data mining without express permission"; the public API is governed by separate API terms — [Poly Haven license](https://polyhaven.com/license)
- Poly Haven public API (https://api.polyhaven.com, Swagger docs) is "Free to use for any purpose, personal or commercial, forever"; building on the live API requires a "Powered by Poly Haven" credit (per README; the assets themselves still need no attribution) — [Poly-Haven/Public-API](https://github.com/Poly-Haven/Public-API)
- Kenney: all game assets on asset pages are CC0; commercial use allowed; attribution not required (optional credit; don't use Kenney logo standalone) — [Kenney support](https://kenney.nl/support)
- Quaternius: each kit is under CC0 or the "QAL License"; both permit commercial use; QAL "does not allow direct reselling"; attribution not required under either. Check each kit page for which license applies — [Quaternius FAQ](https://quaternius.com/faq.html)
- BlenderKit: only 2 licenses (Royalty Free and CC0); "Everything you download is available for commercial use"; downloads require the BlenderKit Blender add-on (no direct download) — [BlenderKit licenses (via search snippet)](https://www.blenderkit.com/docs/licenses/); 48,000+ free assets under RF and CC0 usable commercially — [CG Channel, Sep 2025](https://www.cgchannel.com/2025/09/get-over-48000-free-3d-models-materials-and-hdris-from-blenderkit/)
- Sketchfab: each downloadable model is under the Sketchfab Standard License (commercial and non-commercial use, all media) or a Creative Commons license; CC-BY and CC0 allow commercial use, CC-BY-NC does not; license filters exist in search — [Sketchfab licenses](https://sketchfab.com/licenses); [Sketchfab license filters blog](https://sketchfab.com/blogs/community/refine-downloadable-model-searches-with-new-license-filters)
- Claim (single secondary source): Sketchfab's paid store closed and migrated to Epic's Fab; only CC-BY and Standard content migrated; CC0/BY-SA/NC/ND stay on Sketchfab and free downloads + download API still work as of mid-2026 — [licenseorg.com Sketchfab guide](https://licenseorg.com/guide/3d-assets/sketchfab) (unverified against Epic/Sketchfab official docs)
- Fab: free assets generally licensed for commercial use, but terms vary by asset/seller (secondary source; Fab Standard License text not retrieved) — [licenseorg.com Fab vs Sketchfab](https://licenseorg.com/compare/fab-vs-sketchfab)
- blender-mcp already integrates Poly Haven (no API key, CC0) and Sketchfab (API key required) as asset search/download tools — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)

### Inferences
- For a monetized channel, the zero-risk set is Poly Haven + Kenney + Quaternius CC0 kits + BlenderKit (both licenses) + Sketchfab filtered to CC0. CC-BY Sketchfab models are usable but require a credit line in the video description; keep a per-asset attribution log (asset URL, author, license) in the repo.
- Poly Haven is the best scriptable source (HDRIs/PBR textures/some props) — a pipeline script can call `api.polyhaven.com` instead of scraping; respect the API terms and add "Powered by Poly Haven" in project docs if the API is used programmatically.
- Kenney/Quaternius are low-poly stylized and match the @issoexisteig look well for environment props (furniture, kitchen, tools), but they rarely include specific Brazilian household machines (electric shower "chuveiro elétrico", disjuntor, ceiling fan internals). Those are simple primitive shapes (cylinders, boxes, blades) and are cheaper to build procedurally with bpy/Geometry Nodes, which also keeps the art style consistent.
- Synty POLYGON packs are paid (commonly ~US$20–150 per pack on their store/Unity/Fab); their EULA typically forbids redistribution of raw assets but allows use in rendered content — not verified this session.

### Gaps
- Exact Synty/POLYGON prices and EULA terms for rendered video use were not retrieved.
- Fab Standard License full text and whether "free" Fab assets permit non-game (video) commercial use — not retrieved from Epic.
- BlenderKit free-tier vs. Full Plan license differences (whether any assets are paywalled) and its ToS on automated downloads — page redirected (blendkit.com) and wasn't read.
- Poly Haven API rate limits / User-Agent requirements not stated in README.

## 2. Character creation, rigging and Python-driven animation

### Takeaway
For a simple low-poly robot, Mixamo is the wrong tool (humanoid-only auto-rig); the most automatable path is a hand-built (scripted) armature of a few bones — or Rigify (built-in, free) — with rigid parenting of robot parts to bones, shape keys for eyes/face, and procedural keyframes/F-curve modifiers written in Python. Auto-Rig Pro is a cheap paid option (US$25 core / US$50 full) if a humanoid-ish rig and retargeting are needed.

### Cited Findings
- Mixamo: characters and animations are royalty-free for personal, commercial and non-profit projects (games, films) — [Adobe Mixamo FAQ](https://helpx.adobe.com/ca/creative-cloud/faq/mixamo-faq.html)
- Mixamo auto-rigger and animation library are for bipedal humanoids only; extra limbs, wings, tails, large hair/clothing may not work — [Adobe Mixamo FAQ](https://helpx.adobe.com/gr_en/creative-cloud/faq/mixamo-faq.html)
- Mixamo restriction: you cannot distribute the raw character/animation files (asset packs, stock sites) — [Adobe community licensing FAQ](https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775) (2021–2022 post; check current terms)
- Auto-Rig Pro (Superhive, by Artell): core only US$25; full version US$50 (adds Smart biped recognition, FBX/glTF export to Unreal/Unity, Remap retargeting tool); 10 seats US$162, 20 seats US$227; extra 12 months support = 25% of price; Quick Rig add-on US$12.50; compatibility listed as Blender 2.93–5.2 — [Superhive Auto-Rig Pro](https://superhivemarket.com/products/auto-rig-pro?variant=265); [Artell creator page](https://superhivemarket.com/creators/artell)
- Meshy lists "AI Auto Rigging" and an animation library (Free: 20 animations; Starter+: 500+) — [Meshy pricing](https://www.meshy.ai/pricing)

### Inferences
- Mixamo is web-only with no official public API; automating it would mean browser automation against Adobe login, which is fragile and ToS-risky — not recommended for a headless pipeline. A "chubby robot" with humanoid proportions (2 arms, 2 legs, head) can technically be rigged by Mixamo if it is T-posed, but a robot made of rigid parts doesn't need skin weights at all.
- Recommended scripted approach (general Blender knowledge, not sourced this session):
  - Build robot from separate parts (head, body, arms, antenna). Create an armature by `bpy.data.armatures.new` with ~8–12 bones (root, body, head, antenna, upper/lower arm L/R, hand L/R). Parent each mesh part to a bone (`parent_type='BONE'`) — rigid parenting, no weight painting needed.
  - Expressions: shape keys on the face/screen mesh (blink, smile, surprised) or, simpler and very stylized, a face texture/emissive "screen" whose eye shapes are separate objects scaled on Z for blinking. Keyframe via `key_block.value` + `keyframe_insert("value")`.
  - Procedural motion: idle bounce/breathing with sine-based keyframes or F-curve "Noise"/"Generator" modifiers (`fcurve.modifiers.new('NOISE')`); squash-and-stretch by keying body scale; wave = keyed rotation on upper/lower arm bones; head-tracking with a "Damped Track" constraint to an empty that the script animates toward the point of interest.
  - Store reusable "actions" (wave, nod, surprised, point) in a library .blend and append them per scene; use NLA strips to sequence them from a script timeline (JSON shot list -> NLA).
- Rigify (bundled, free) is overkill for a rigid robot but useful if the mascot needs IK legs/walk cycles; its generate step can be called from Python (`bpy.ops.pose.rigify_generate`) on a metarig.
- AccuRIG (Reallusion, free) is humanoid-focused like Mixamo and GUI-driven; no evidence gathered that it can be scripted.

### Gaps
- Current Adobe Mixamo terms (2026) — only older FAQ/community posts found; Mixamo's long-term availability not verified.
- AccuRIG license/automation details not researched (no source fetched).
- Rigify API stability across 5.x not verified.

## 3. AI text-to-3D / image-to-3D generators

### Takeaway
None of the strong open-source generators (Hunyuan3D-2, TRELLIS) officially support AMD GPUs on Windows — they target NVIDIA CUDA — so on an RX 6600 (8 GB) local generation is impractical; cloud services (Meshy, Tripo, Rodin) are the realistic route, and only paid tiers give clean commercial ownership (Meshy free = CC BY 4.0 with attribution; Tripo free = reportedly non-commercial). Hunyuan3D's license also excludes the EU, UK and South Korea (Brazil is inside the licensed territory).

### Cited Findings
- Hunyuan3D-2: 6 GB VRAM for shape only, 16 GB for shape + texture; supports macOS/Windows/Linux; Hunyuan3D-2.1 open-sourced June 13, 2025 (PBR texture model); 2mini 0.6B shape models (Mar 2025); repo includes a `blender_addon.py` that talks to a locally running API server — [Tencent-Hunyuan/Hunyuan3D-2](https://github.com/Tencent-Hunyuan/Hunyuan3D-2)
- Hunyuan3D license: territory = worldwide except EU, UK, South Korea; >1M MAU products must request a license from Tencent; Tencent claims no rights in outputs; outputs cannot be used to improve other AI models; publicly published machine-generated content must be clearly identified as machine-generated; Hong Kong law — [Hunyuan3D-2 LICENSE](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-2/main/LICENSE)
- TRELLIS (Microsoft): MIT license (some submodules differ); requires NVIDIA GPU with ≥16 GB; tested only on Linux, Windows "not fully tested"; needs CUDA toolkit (11.8/12.2) and flash-attn/xformers; outputs GLB meshes, Gaussians (PLY), radiance fields — [microsoft/TRELLIS](https://github.com/microsoft/TRELLIS)
- Meshy: Free plan 100 credits/mo (up to 10 assets), outputs licensed CC BY 4.0 (commercial use allowed with attribution to Meshy); paid plans "Private & Customer owned" ("you own all assets you create"); prices shown in BRL: Starter R$54/mo, Pro R$107.90/mo (R$53.95/mo yearly, 1,000 credits, API & MCP access), Premium R$216/mo, Studio ~R$375–380/mo; API not included on Free/Starter; Black Friday Nov 23–Dec 2, 2026 up to 50% off yearly — [Meshy pricing](https://www.meshy.ai/pricing)
- Tripo: free plan outputs CC BY 4.0 described as non-commercial / no commercial rights; commercial rights on paid tiers; free credits conflict (200 vs 300/mo); Pro/Professional ~US$15.90–20/mo (3,000 credits) — aggregator sources: [costbench Tripo free plan](https://www.costbench.com/software/ai-3d-generation/tripo-ai/free-plan/), [toolradar](https://toolradar.com/tools/tripo-ai/pricing), [Tripo credits guide](https://www.tripo3d.ai/getting-started/zero-to-3d-getting-started-credits-pricing-guide); official [tripo3d.ai/pricing](https://www.tripo3d.ai/pricing) returned 403
- Hyper3D Rodin and Tencent Hunyuan3D cloud are callable from blender-mcp (`generate_3d`) with API keys (`BLENDERMCP_HYPER3D_API_KEY`; Tencent SecretId/SecretKey) — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)

### Inferences
- RX 6600 has 8 GB VRAM: even on NVIDIA, Hunyuan3D shape-only (6 GB) would barely fit and texture (16 GB) would not; TRELLIS needs 16 GB. On AMD/Windows, ROCm/PyTorch support for consumer RDNA2 is limited (AMD's HIP SDK Windows requirement table shows conflicting support marks for RX 6600/gfx1032 across versions — see section 6), and DirectML is not a supported backend for these repos. Treat local AI 3D generation as not viable on this machine.
- AI-generated meshes are typically dense, triangulated and need retopology/decimation to look "clean low-poly"; for simple appliances, procedural modeling in bpy gives more control and consistent style. AI generators are most useful for one-off complex props or a first draft of the mascot.
- If using Meshy free tier, add "3D model generated with Meshy (CC BY 4.0)" to captions; under Hunyuan3D terms, disclose AI-generated content in posts.

### Gaps
- Rodin/Hyper3D current pricing and license were not retrieved.
- No first-hand benchmark of output quality for household appliances.
- TRELLIS.2 status/requirements not found in the fetched README.

## 4. Blender built-ins and add-ons for a scripted stylized pipeline

### Takeaway
Everything needed for the @issoexisteig look is built into Blender and free: EEVEE with Shader to RGB + Color Ramp for toon shading, inverted-hull (Solidify, flipped normals) or Line Art/Grease Pencil for outlines, Geometry Nodes for procedural appliances and water-spray streams, and simple empties/constraints for camera rigs — all fully controllable from Python.

### Cited Findings
- Blender 5.0 EEVEE release notes exist but surfaced no EEVEE-specific driver requirements — [Blender 5.0 EEVEE notes](https://developer.blender.org/docs/release_notes/5.0/eevee/)
- Blender 5.1 added Raycast nodes (Geometry Nodes/shading) — [Phoronix, Blender 5.1 released](https://phoronix.com/news/blender-5.1-released)

### Inferences (general Blender knowledge; not re-verified against 5.2 docs this session)
- Toon/cel shading: EEVEE-only "Shader to RGB" node -> Color Ramp (Constant interpolation) -> Emission gives 2–3 band cel shading; pairs well with flat orange/white mascot materials. Cycles does not support Shader to RGB, which is another reason to render with EEVEE.
- Outlines: (a) inverted hull — Solidify modifier with flipped normals + backface-culled black material (cheap, scriptable, works in EEVEE); (b) Line Art modifier generating Grease Pencil strokes (prettier, slower); (c) Freestyle (Cycles/EEVEE, slower).
- Water spray for the electric shower: Geometry Nodes instancing small stretched spheres along curves with a time-driven offset is far cheaper and more stylized than Mantaflow fluid simulation (bake-heavy, hard to keep cartoony); particle systems are an alternative.
- Grease Pencil (v3 in 4.3+) is good for hand-drawn arrows, labels, sparkles and "electricity" effects over 3D.
- Camera rig: camera parented to an empty with Track To/Damped Track constraint to a target empty; scripted dolly/push-in keyframes; 1080x1920 set via `scene.render.resolution_x/y`. Text can be done in Blender (text objects) or composited later in FFmpeg/another tool.
- Free add-ons worth considering: BlenderKit (asset browser, free tier), Poly Haven's own add-on is paid ("Poly Haven Asset Browser" on Superhive) but the API is free; for headless scripts, add-ons are mostly unnecessary.

### Gaps
- No source fetched confirming Shader to RGB behavior/availability in Blender 5.2 LTS specifically.
- "Blender 5.2 LTS" release status/date not verified in this session (Auto-Rig Pro lists compatibility up to 5.2, implying 5.2 exists — [Superhive](https://superhivemarket.com/products/auto-rig-pro?variant=265)).

## 5. Blender MCP servers vs. headless scripts

### Takeaway
ahujasid/blender-mcp (now published as `mcp-for-blender`) lets Claude drive a running, GUI Blender over an unauthenticated localhost socket and execute arbitrary Python; it's handy for interactive exploration and asset search (Poly Haven/Sketchfab/Rodin), but for a reproducible, batch, headless video pipeline `blender -b file.blend -P script.py` (driven by Claude Code via shell) is simpler, safer and version-controllable.

### Cited Findings
- blender-mcp: "Community plugin to control Blender 3D with any LLM"; can create/modify objects, apply materials, take viewport screenshots to check its work, run Blender Python — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)
- Architecture: Blender add-on runs a socket server on `localhost:9876` (BLENDER_HOST/BLENDER_PORT); MCP server runs via `uvx mcp-for-blender`; add-on installable with `uvx mcp-for-blender install-addon`; Claude Code setup: `claude mcp add blender uvx mcp-for-blender` — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)
- Security: `execute_blender_code` runs arbitrary Python; the socket has no authentication or encryption (anyone reaching the port can run Python); keep on localhost; optional `BLENDER_MCP_SAFE_MODE=1` blocks file access, subprocesses and network in scripts — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)
- Requirements: Blender 3.0+, Python 3.10+; some features (World Labs Gaussian-splat worlds) need Blender 5.3+; upgrade via `uvx mcp-for-blender@latest update` (versions before 2.1.7 lack `update`) — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)
- Integrations: Poly Haven (no key), Sketchfab (API key), Hyper3D Rodin (`generate_3d`, API key, free trial key only in main-site mode), Tencent Hunyuan3D cloud (SecretId/SecretKey) — [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)

### Inferences
- Installing it requires `uv` and an MCP registration — per project rules, needs user authorization before install.
- MCP needs Blender's GUI open (the add-on server lives in a running session); it doesn't fit unattended batch rendering. Its main value: visual feedback (viewport screenshots) while designing the mascot/scenes. A middle path: Claude Code writes scripts, runs `blender -b -P build_scene.py -- args` and renders a few preview frames (PNG) that Claude inspects with its Read tool — same feedback loop, no open socket.
- Security: an unauthenticated port + arbitrary code execution means any local process (or LAN if bound wrongly) could run code; also prompt-injection risk from downloaded asset metadata. Keep SAFE_MODE on if used, bind to 127.0.0.1, close Blender when done.

### Gaps
- Other Blender MCP servers (e.g., forks, official Blender Foundation efforts) were not surveyed.
- Latest blender-mcp version number not stated on the page.

## 6. AMD RX 6600 + Blender 5.x: Cycles HIP, EEVEE performance, render times

### Takeaway
RDNA2 cards (RX 6000, incl. RX 6600) have been supported by Cycles HIP on Windows since Blender 3.0 and remain within Blender 5.x's AMD baseline; Blender 5.0 requires Adrenalin 24.9.1+ on Windows, and 5.1 enabled HIP-RT hardware ray tracing by default. For stylized toon videos EEVEE is the better choice; I found no reliable benchmark for RX 6600 EEVEE at 1080x1920, so timing must be measured locally.

### Cited Findings
- Blender 3.0 introduced HIP for RDNA/RDNA2 discrete GPUs on Windows (RX 5000/6000), requiring Radeon 21.Q4/21.12.1+ drivers — [code.blender.org, Next level support for AMD GPUs (2021)](https://code.blender.org/2021/11/next-level-support-for-amd-gpus/); [devtalk Cycles AMD HIP feedback](https://devtalk.blender.org/t/cycles-amd-hip-device-feedback/)
- Blender 5.0: Windows AMD driver minimum raised to Adrenalin 24.9.1 / Radeon Pro 24.Q4 — [Blender 5.0 Cycles release notes](https://developer.blender.org/docs/release_notes/5.0/cycles/)
- AMD baseline for 5.0 is stated differently by secondary sources (GCN4+ vs "RDNA1 (unchanged)"); both include RDNA2 — [BlenderArtists, System requirements for Blender 5.0](https://blenderartists.org/t/system-requirements-for-blender-5-0/1602460); [Blender 5.0 core notes](https://developer.blender.org/docs/release_notes/5.0/core/)
- HIP-RT considered stable in 5.0, enabled by default in 5.1 — [Phoronix, Blender 5.1 released](https://phoronix.com/news/blender-5.1-released)
- Known issue in 4.5: RDNA2 GPUs on Windows show artifacts in volume rendering (#139071); fix status in 5.x not found — [Blender 4.5 Cycles notes](https://developer.blender.org/docs/release_notes/4.5/cycles/)
- AMD's HIP SDK Windows requirements list RX 6600 (gfx1032); one version shows it validated, the 7.1.1 page shows unsupported marks — conflicting (this concerns the HIP SDK for developers/ROCm, not Blender's bundled HIP kernels) — [ROCm Windows reqs 7.1.1](https://rocm.docs.amd.com/projects/install-on-windows/en/docs-7.1.1/reference/system-requirements.html); [6.2.4](https://rocm.docs.amd.com/projects/install-on-windows/en/docs-6.2.4/reference/system-requirements.html)

### Inferences
- Blender ships its own precompiled HIP kernels, so Cycles on RX 6600 should work with an up-to-date Adrenalin driver even if ROCm/PyTorch (for AI tools) does not officially support gfx1032 on Windows.
- Avoid volumetrics in Cycles on this card (known RDNA2 Windows artifacts) — another reason to prefer EEVEE + fake effects.
- Render-time estimate (rough, unbenchmarked): a simple low-poly toon scene in EEVEE at 1080x1920 with low samples (e.g., 16–32 TAA samples), no raytracing, no motion blur could plausibly render in roughly 0.5–2 s/frame on an 8 GB RDNA2 card -> ~15–50 min for 1,500 frames. Cycles with denoising would be much slower (likely 10–60+ s/frame). Verify with a 30-frame test.
- Tips: render to PNG image sequence (resumable, crash-safe; `--render-anim` with frame ranges), then encode with FFmpeg; split frame ranges across 2 Blender processes only if VRAM allows (8 GB is tight — usually one EEVEE process at a time is best on a single GPU); use Simplify (max subdivision, texture limit), disable shadows/raytracing where not needed, keep textures small, use emission/toon materials. Headless EEVEE on Windows works with `blender -b` since it still has GPU access.

### Gaps
- Official Blender 5.2 LTS GPU requirements page (blender.org/download/requirements) returned 403; Blender manual GPU rendering page also 403.
- No benchmark data for RX 6600 EEVEE (Next) performance at 1080x1920 was found.
- Whether the RDNA2 volume artifact (#139071) was fixed in 5.x is unknown.
