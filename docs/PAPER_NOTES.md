# Paper notes for the Week 4 tool

*2026-11-18. These notes cover only the four points the Week 4 plan needs from the two papers: OmniFall [1] and Jitkrittum et al. [2]. They are not full summaries.*

**How reliable these notes are:**
- Text in "quotation marks" is quoted from the paper.
- Where a point comes from a model-made summary of an appendix I didn't read word for word, it is marked **(appendix, via summary)**. Those are worth spot-checking in the paper before quoting them to the team.

[1] Schneider et al., *OmniFall: From Staged Through Synthetic to Wild*, arXiv 2505.19889 (v3, July 2026). https://arxiv.org/html/2505.19889
[2] Jitkrittum et al., *When Does Confidence-Based Cascade Deferral Suffice?*, NeurIPS 2023, arXiv 2307.02764. https://arxiv.org/abs/2307.02764

---

## 1. OmniFall's label definitions

**The classes.** There are 16 classes, which pair a transition with the state that follows it:
- walk
- fall / fallen
- sit_down / sitting
- lie_down / lying
- stand_up, standing
- kneel_down / kneeling
- squat_down / squatting
- crawl, jump, other

**Definitions (appendix, via summary):**

| Class | Definition |
|---|---|
| fall | "Uncontrolled descent from any prior state." |
| fallen | "On the ground … after a fall. Begins when inertia-driven motion stops." It can include small movements on the ground. |
| sit_down / sitting | "Controlled transition to a seated position on a chair, bed, or ground" / "Resting in a seated position." |
| lie_down / lying | "Intentional transition to a lying position (in contrast to fall)" / resting after lying down on purpose. |
| stand_up | "Rising from fallen, lying, or sitting." |

**What separates a fall from a sit or lie-down is control,** not where the person ends up.
- "Only an uncontrolled descent warrants an alert" (appendix, via summary).
- lie_down was included "since avoiding confusion between lying down and falling has great practical relevance" (Sec. 3).

**Where segments start:**
- A transition starts at "the first frame where the motion visibly diverges from the preceding activity."
- A state starts when the person reaches a resting posture.
- The paper gives no frame-exact rule for where a fall ends and fallen begins, beyond "inertia-driven motion stops". Disputed boundaries were settled by team discussion.

**Edge cases they mention (appendix, via summary):**
- **Getting straight back up:** a person who gets up right after falling has a fall with no fallen segment.
- **Sit then lie down:** this counts as two events only if a pause between them can be seen.

**Occlusion:**
- The OCCU dataset has "30 falls [that] become partially occluded near the end" (Sec. 2). The wild test set includes "occlusion, and clutter" (Sec. 3).
- No written rule was found for labelling a fallen person who is partly hidden. Annotators settled hidden or out-of-frame cases by discussion.

**Why fallen is a separate label:**
- "Interviews with medical professionals identified a fall/fallen distinction as clinically essential for catching 'long-lie' episodes" (Sec. 3).
- Long-lie episodes "increase one-year mortality significantly" (intro).
- A separate state label also lets a system flag someone who is down even if it missed the fall itself (appendix, via summary).

**What we take from this:**
- `fall` is defined by **uncontrolled** descent.
- `onset` is the first frame where the motion visibly diverges.
- `ground` is when the momentum stops.
- Getting straight back up gets its own label.
- Sit-then-lie is two events only if there is a visible pause.
- We write our own rule for partly hidden falls, because OmniFall doesn't give one.

## 2. OmniFall's cross-view and cross-domain splits

**Splits (appendix, via summary):**
- **Cross-subject:** for example, CMDFall trains on odd-numbered subjects and tests on even-numbered ones.
- **Cross-view:** CMDFall trains on camera 1 and tests on cameras 2, 3, 4 and 6.
- **Synthetic set:** split at random, plus splits that hold out ages, body types or ethnicities.
- **Wild test set (OF-ItW):** never used for training.
- The stated aim is "comparability across domains" (Sec. 3).

**What happens on footage the model hasn't seen (appendix, via summary; Table 2).** Models trained on staged data do well on their own data and badly on wild clips. Figures are Fall F1 / Fallen F1:

| Trained on | Same dataset | Wild clips |
|---|---|---|
| CMDFall | 93.0 / 90.9 | 52.3 / 16.6 |
| Le2i | 100 / 97.7 | 58.8 / 33.1 |
| UP-Fall | 72.9 / 57.1 | 16.9 / 3.2 |

- The paper's own verdict: "No staged dataset displays good OOD generalization."
- **Fallen is hit hardest.** Models confuse fallen with lying down on purpose (abstract).
- Training on synthetic video alone did *better* on the wild clips (64.2 / 42.3) than training on all the staged data (61.2 / 39.4).

**What we take from this:**
- Split by scene, view or person, never by frame.
- Report results on new views and domains separately.
- Expect a drop on held-out clips, especially in telling fallen apart from lying down on purpose. That's why the Flow and CAUCAFall results are reported separately, and the lie-down clips matter.
- Our held-out Flow clips test a **new view and scene**, and our held-out CAUCAFall clips test **new people**. Neither test is as tough as OmniFall's "wild" test.

## 3. Jitkrittum et al.: when a confidence-based hand-off cannot help

**The setup:**
- Model 1 hands an input to model 2 when its confidence is below a cut-off.
- The best possible rule hands an input over when **model 2's chance of being right, minus model 1's, is larger than the cost of calling model 2** (Prop. 3.1, in words).
- Model 1's confidence matches that rule only when ranking inputs by model 1's confidence gives the same order as ranking them by model 1's advantage over model 2 (Lemma 4.1).
- A clean special case: "confidence-based deferral is optimal when the downstream model has a constant error probability."

**Three cases where confidence-based hand-off falls short (confirmed):**
1. **A specialist second model.** Model 2 is excellent on some inputs and no better than guessing on others. Model 1's low confidence sends both kinds over, and the second kind gains nothing.
2. **Label noise.** On inputs whose labels are wrong or truly ambiguous, both models are at chance. Handing them over "wastefully forward[s] samples where h(2) performs no better than h(1)."
3. **Distribution shift.** Model 1's confidence is calibrated on its training data and may not hold on new data.

**What they propose instead:**
- A small **learned hand-off rule** trained on model 1's outputs: its entropy and top probabilities, fed to a small neural network.
- It needs held-out labelled data: they used **5,000 examples (CIFAR-100) and 10,000 (ImageNet)** (appendix, via summary).
- Image classification only. The paper calls its list of failure cases "not exhaustive".

**When a hand-off can't help at all.**
- **There is no general theorem for this.** The paper doesn't state one.
- **It follows from the best-rule formula.** If model 2 is no more likely to be right than model 1 on the inputs handed over, any hand-off only adds cost.
- **A sweep is not the best-case benchmark.** The "deferral curve" is the cascade's error at each hand-off rate, traced out by sweeping the cut-off. The best possible rule, by contrast, needs the true label, so it can only be computed offline.

**What we take from this:**
- **Week 3 was the "no gain" case.** Gemma matched Jev on all 80 frames, so model 2 was never more likely to be right, and the hand-off fixed 0 of 3 mistakes.
- **This week's Jev check is just this test.** For each tool miss or false alert, we look at whether Jev was right. If not, handing those events to Jev can't help, and we don't propose it.
- **Truly unclear events are the label-noise case.** Sending them to another model wastes the call. Our policy logs them for **human review** instead.
- **The distribution-shift case is why the held-out clips differ in scene and people.** Any score cut-off tuned on development clips may not hold there.
- **A learned hand-off rule needs thousands of labelled examples.** We have about 30 events, so we don't build one. This also answers the Week 4 instruction to add a learned model only if there is enough labelled data.
- **The tool's score is not a calibrated probability.** It must not be used as a confidence for handing off.

## 4. Measuring alert delay and time to detect
- **OmniFall has no delay or time-to-detect metric.**
  - Its event-level measure is segment F1 at overlap thresholds (F1@IoU 10/25/50), plus edit score and frame accuracy (via summary).
  - Its evaluation is **offline**: whole videos are labelled and segmented. The paper never says it is causal; that is our reading.
- **Jitkrittum is about cost and accuracy,** not time.

**What we take from this:**
- Neither paper gives a live-alert delay measure, so **ours is our own:** `alert_time − ground` (main) and `alert_time − onset`. Both are measured on a causal run, in which no future frames are used.
- We don't use segment F1. It measures how well a whole timeline is segmented, not whether an alarm went off in time.
- OmniFall's fall/fallen split gives the reference point. We measure delay from **`ground`**, the start of fallen, because an alert can't fairly be expected before the person is down.
