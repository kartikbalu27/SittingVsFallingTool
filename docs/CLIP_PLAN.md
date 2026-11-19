# Clip plan: Flow prompts and CAUCAFall selection

*Week 4, Step 3. Written 2026-11-18, before any tuning.*

## How to generate (Google Flow)
- **Model:** Veo, Fast mode is fine. **Format:** 16:9, 720p or higher, saved as MP4.
- **Saving:** save each clip under `Fortune AI Docs/Week 4/Clips/<set>/<clip_id>.mp4`, where `<set>` is `dev`, `heldout` or `demo`.
- **When to regenerate.** Regenerate a clip (and note it in `notes`) if any of these happen:
  - the camera moves or cuts
  - a second person appears
  - the action isn't what the prompt says, for example he sits instead of falling
  - the action happens after about 5 s
  - the person isn't seen **standing in full view for at least the first second**. The tool needs a standing reference height.
  - the motion looks like slow motion
- **Flow's content filter** rejected the Week 3 prompt that used "dizzy" and "slump". These prompts avoid medical words (dizzy, collapse, faint, unconscious, injured). If one is still rejected, use the shorter fallback under it.
- **Keeping held-out clips blind:**
  - You'll see the held-out clips while generating them. That's fine.
  - **Please don't send them to me or run anything on them** until the freeze (Step 7).
  - For the demo clips, generate them, save them, and leave them alone until Step 9.

## The three looks
| Set | Scene | Camera | Person |
|---|---|---|---|
| **dev** | Same as Week 3: a large warehouse with metal shelving and pallets | Fixed, mounted high in a corner | Man, grey work shirt, jeans |
| **heldout A** (ho1–ho4) | A bright loading dock: roller doors, yellow floor markings, stacked plastic crates | Fixed, mounted on a side wall at about 2.5 m, looking **side-on** across the floor | Woman, navy overalls, orange hi-vis vest, hair tied back |
| **heldout B** (ho5–ho8) | A narrow aisle between tall racks of cardboard boxes, cooler white lighting | Fixed, mounted at the **end of the aisle** looking straight down it | Same woman as heldout A |
| **demo** | A small stockroom with wooden shelves and a desk | Fixed, mid-height corner camera | Man, dark blue hoodie, black trousers |

The held-out looks differ from dev in **scene, camera angle and person**. This follows OmniFall's cross-view and cross-domain idea.

---

## Dev prompts (5)

**Shared opening for all dev prompts:**
> Fixed security camera footage, mounted high in a corner of a large warehouse with metal shelving and pallets, 16:9, real time (no slow motion), no camera movement, no cuts, no text or timestamps. One man in a grey work shirt and jeans, fully visible and standing at the start.

Paste the opening, then the action:

| clip_id | Label it should get | Action (paste after the opening) |
|---|---|---|
| `d1_crate_sit` | sit | He walks to a wooden crate in the middle of the floor and, within the first 3 seconds, calmly sits down on it. He stays seated on the crate, relaxed, for the rest of the clip. Realistic, CCTV look. |
| `d2_lie_down` | lie_down | He walks into the open floor area, and within the first 4 seconds he slowly and carefully lowers himself to the floor, first kneeling, then lying down on his back to rest with his hands behind his head. He stays lying there calmly for the rest of the clip. Realistic, CCTV look. |
| `d3_kneel_shoe` | kneel | He walks forward, stops, and within the first 3 seconds kneels down on one knee to tie his shoelace. He stays kneeling, tying the lace, for the rest of the clip. Realistic, CCTV look. |
| `d4_fall_forward` | fall (plain view) | He walks briskly across the open floor and, within the first 3 seconds, trips over a pallet strap and falls forward onto the floor, landing on his front. He stays on the floor, not getting up, for the rest of the clip. Realistic, CCTV look. |
| `d5_fall_behind_boxes` | fall (partly hidden) | He walks behind a waist-high stack of cardboard boxes. Within the first 3 seconds, as he passes behind it, he trips and falls sideways to the floor. His upper body is visible above the boxes as he starts to fall; once he is down, only his head and shoulders show beside the stack. He stays on the floor for the rest of the clip. Realistic, CCTV look. |

**Fallback for `d4` and `d5`, if rejected:** replace the action with
> He walks, trips on a strap, and ends up lying on the floor (behind the boxes, for `d5`). He stays there until the clip ends.

---

## Held-out prompts (8). Generate, save, and don't send them to me until Step 7

**Opening for ho1–ho4 (loading dock):**
> Fixed security camera footage, mounted on a side wall about 2.5 metres up, looking side-on across a bright warehouse loading dock with roller doors, yellow floor markings and stacked plastic crates, 16:9, real time (no slow motion), no camera movement, no cuts, no text or timestamps. One woman in navy overalls and an orange hi-vis vest, hair tied back, fully visible and standing at the start.

**Opening for ho5–ho8 (narrow aisle):**
> Fixed security camera footage, mounted at the end of a narrow warehouse aisle and looking straight down it, tall racks of cardboard boxes on both sides, cool white lighting, 16:9, real time (no slow motion), no camera movement, no cuts, no text or timestamps. One woman in navy overalls and an orange hi-vis vest, hair tied back, fully visible and standing at the start.

| clip_id | Opening | Label it should get | Action (paste after the opening) |
|---|---|---|---|
| `ho1_sit_floor` | dock | sit | She walks to a clear spot on the floor and, within the first 3 seconds, sits down on the floor with her back against a stack of crates and her legs stretched out, taking a break. She stays sitting there, relaxed, for the rest of the clip. Realistic, CCTV look. |
| `ho2_sit_crate` | dock | sit | She walks to an upturned plastic crate and, within the first 3 seconds, sits down on it to check a clipboard. She stays seated for the rest of the clip. Realistic, CCTV look. |
| `ho3_lie_down` | dock | lie_down | She walks into the open floor area and, within the first 4 seconds, slowly lowers herself onto the floor and lies down on her side to stretch out her back. She stays lying there calmly for the rest of the clip. Realistic, CCTV look. |
| `ho4_fall_plain` | dock | fall (plain view) | She walks quickly across the dock and, within the first 3 seconds, slips on a wet patch and falls backward onto the floor. She stays on the floor, not getting up, for the rest of the clip. Realistic, CCTV look. |
| `ho5_fall_hidden_rack` | aisle | fall (partly hidden) | She walks down the aisle and, within the first 3 seconds, trips on a loose box and falls sideways; her lower body is hidden behind a pallet of boxes on the floor of the aisle, but her head and shoulders stay visible as she goes down and while she lies on the floor. She stays on the floor for the rest of the clip. Realistic, CCTV look. |
| `ho6_fall_hidden_cart` | aisle | fall (partly hidden) | A loaded flatbed cart is parked in the aisle in front of the camera. She walks down the aisle behind the cart and, within the first 3 seconds, trips and falls forward to the floor behind it; the cart hides most of her body once she is down, with only her head and one arm visible. She stays on the floor for the rest of the clip. Realistic, CCTV look. |
| `ho7_crouch` | aisle | crouch | She walks down the aisle and, within the first 3 seconds, crouches down to read a label on a box on the bottom shelf. She stays crouched, reading, for the rest of the clip. Realistic, CCTV look. |
| `ho8_walk` | aisle | none (no event) | She walks slowly down the aisle away from the camera, glancing at the shelves, then turns and walks back toward the camera. She stays upright the whole time. Realistic, CCTV look. |

**Fallback for the falls** (ho4–ho6), if rejected:
> She walks, trips, and ends up lying on the floor (behind the pallet / behind the cart). She stays there until the clip ends.

---

## Demo prompts (2). Generate and save. They're not used until Step 9

**Opening:**
> Fixed security camera footage, mounted in a corner at mid-height in a small stockroom with wooden shelves and a desk, 16:9, real time (no slow motion), no camera movement, no cuts, no text or timestamps. One man in a dark blue hoodie and black trousers, fully visible and standing at the start.

| clip_id | Label it should get | Action (paste after the opening) |
|---|---|---|
| `demo_fall` | fall | He carries a small box across the room and, within the first 3 seconds, trips on the edge of a rug and falls onto the floor, dropping the box. He stays on the floor for the rest of the clip. Realistic, CCTV look. |
| `demo_sit` | sit | He walks over and, within the first 3 seconds, sits down on the floor next to the desk with his legs crossed to sort through a box. He stays sitting for the rest of the clip. Realistic, CCTV look. |

---

## CAUCAFall (real staged clips)
- **Source:** [Mendeley Data, version 5](https://data.mendeley.com/datasets/7w7fccy7ky/5) (DOI 10.17632/7w7fccy7ky.5). Paper: [Data in Brief 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9508401).
- **Licence:** CC BY 4.0, stated on the dataset page. The site footer also says rights are reserved for "text and data mining, AI training and similar technologies", with Creative Commons terms applying to open-access content. We only run models on it; we don't train anything. Still, I've put it in the supervisor question (gap 26).
- **What it has:** 10 people, each in one simulated home room, filmed by one fixed corner camera at 2.15 m (infrared at night).
  - **5 kinds of fall:** forward, backward, left, right, and falling from sitting.
  - **5 everyday actions:** walking, hopping, picking up an object, **sitting**, **kneeling**.
  - Occlusion is a stated feature, but which clips have it isn't listed.
  - Videos are `.avi` at 23 fps, with PNG frames and per-frame fall / no-fall labels. **We don't use their labels.** We label to our own definitions.
- **What it doesn't have:** lying down on purpose, or crouching. The Flow clips cover those.

**Selection, fixed now by subject number rather than by looking at the clips:**

| Split | Subjects | Clips per subject |
|---|---|---|
| dev | Subject 1, Subject 2 | Fall forward, Fall backward, Sitting, Kneeling |
| heldout | Subject 3, Subject 4 | the same four |

- That is 8 dev clips (4 falls, 4 non-falls) and 8 held-out clips (4 falls, 4 non-falls). It's a little more than the plan's "about 6" each, so that falls and non-falls are balanced.
- If a subject's folder is missing or broken, we use the next subject number, and note it.

**Your part:**
1. Download "Download All" from the Mendeley page. It may ask you to sign in.
2. Unzip it to `Fortune AI Docs/Week 4/Clips/caucafall/raw/`.
3. Tell me the folder names, by running `ls` on that folder. **Don't open the Subject 3 and 4 folders.**
4. I then convert only the chosen `.avi` files to MP4, without opening the held-out ones.
