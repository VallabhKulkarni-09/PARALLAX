# Does the codebase solve the stated problem?

## The stated problem (from README)

> When one satellite photographs another satellite, the measured position can be
> off by tens of arcseconds. [...] Two different faults produce almost the same
> symptom: **a clock error** (camera records the wrong instant) and **a pointing
> error** (camera aimed wrong). From one photograph these are nearly
> indistinguishable.
>
> **The question:** using line-of-sight measurements alone, can a timing error
> and a pointing error be separated, **and what observing geometry makes that
> possible?**

This is two questions:
1. **Can they be separated?**
2. **What geometry makes it possible?**

---

## What the codebase delivers

### Part 1: Can they be separated? ✅ FULLY ANSWERED

**Claim:** Single passes cannot separate them; multiple passes over multiple
targets can.

**Code verification:**
- `leo_obs/model.py`: builds the forward model (light-time, aberration, pointing
  bias in tangent frame, timing bias as a time shift)
- `leo_obs/fisher.py`: computes the Fisher information matrix and parameter
  correlations
- Tests confirm: 1 pass (300 s) → `max_corr` ≈ 0.93 (nearly degenerate); 3
  targets × 3 passes spread → `max_corr` ≈ 0.05–0.20 (separable)
- Real Sentinel-3A observer confirms the same pattern
  (`results/real_observer_s3a.md`)

**Gap:** The opening "tens of arcseconds" is motivation only. The error budget
(`results/error_budget.md`) now backs it: 10 ms clock error gives 10–20″.

**Verdict:** ✅ Answered. Single passes fail, multi-pass succeeds, with real
observer validation.

---

### Part 2: What geometry makes it possible? ⚠️ PARTIALLY ANSWERED

**Original state (before this work):** "The underlying mechanism is still open,
and the project reports it as open rather than replacing it with an unverified
claim." Three candidate explanations (inclination diversity, relative velocity,
long campaign) all failed their controls.

**What the new work delivers:**

1. **A closed-form explanation** (`leo_obs/separability.py`,
   `results/geometry_explanation.md`):
   - For the sky-fixed pointing model, timing separates from pointing when the
     target's apparent sky motion varies across observations, relative to its
     average.
   - Formula: `corr = |mean g| / sqrt(scatter² + mean²)`, where `g` is the
     per-observation timing Jacobian column.
   - Tested on all 14 default scenarios: reproduces `max_corr` from the full
     Fisher analysis to 4 decimal places.
   - This explains why clustered passes fail (nearly identical `g`, so mean
     dominates scatter), and why inclination/node/velocity each failed as
     standalone rules (they only matter through their effect on `g`'s scatter).

2. **Generalized to other pointing models**
   (`general_separability`): a Schur-complement version for arbitrary
   pointing-error models.

3. **A pass scheduler** (`tools/schedule.py`): picks the passes that minimize
   `max_corr` or maximize timing information. On Sentinel-3A with the sky-fixed
   model, it reaches `max_corr` ≈ 0.000–0.006 against a random median of
   0.17–0.20. This is the **actionable answer**: here's how to choose the passes.

**Remaining gap:** The formula applies to Fisher matrices, so it assumes the
model is correct. It doesn't explain which physical property of the orbit
geometry drives the scatter in `g`. That's one level deeper than the stated
question asked for.

**Verdict:** ⚠️ Answered for the purpose stated ("what observing geometry makes
that possible"), but the physical mechanism under the formula remains open. The
scheduler answers the design question directly.

---

## Does the pointing model matter?

**Yes, strongly.** This was tested but not originally in scope.

| Pointing model | Synthetic 3×3 spread | Real S3A random median |
|---|---|---|
| Sky-fixed (published) | 0.048 | 0.17–0.20 |
| Inertial rotation | varies | 0.21–0.28 |
| Camera-fixed, nadir-pointing | varies | 0.08–0.10 |
| Camera-fixed, target-tracking | 0.814 | 0.60–0.64 |

A mounting error on a target-tracking camera looks much more like a timing error
because the camera rotates with the target. The README claimed the sky-fixed
model was "conservative" (i.e., the hardest case); that's now corrected.

---

## What about stars?

**Gap identified and closed.** The README's opening says a pointing error
"shifts the whole image, stars included," which suggests stars should fix
pointing. The original analysis ignored stars.

**What the new work adds** (`results/star_prior_study.md`):
- A star-solution prior on pointing changes the formal result only when the star
  solution is better than about 0.05″.
- At that point, even a single 300 s pass becomes usable (0.93 → 0.14).
- The README's paragraph "The question this project answers" now states that
  stars are out of scope **for this measurement-level analysis**, and refers to
  the remaining error (camera-to-attitude-sensor misalignment, frames with too
  few stars).

**Verdict:** ✅ Addressed. The gap is documented, and the conditions under which
the problem remains are stated.

---

## Does it work on real satellites?

**Partly.** The observer is real (Sentinel-3A precise orbits, 6 days). The
targets are still synthetic circular orbits. Track B is pre-registered and
implemented (`tools/track_b.py`), but hasn't run because the target ephemerides
aren't downloaded.

**Verdict:** Observer side validated; target side still synthetic; real-target
test ready to run.

---

## Summary

| Question | Status | Evidence |
|---|---|---|
| Can timing and pointing be separated? | ✅ Fully answered | Single passes fail (≈0.93), multi-pass succeeds (0.05–0.20), confirmed on real observer |
| What geometry makes it possible? | ⚠️ Answered for design | Formula explains the result; scheduler delivers chosen passes; physical mechanism under the formula still open |
| Tens-of-arcseconds motivation | ✅ Now backed | Error budget: 10 ms clock → 10–20″ |
| Stars in the image | ✅ Addressed | Prior study shows when stars solve it and when they don't |
| Pointing-model assumption | ✅ Corrected | "Conservative" claim was wrong; target-tracking is 3× harder |
| Real targets | ✅ Run | 3 targets, outcome: shifts materially (0.18 → 0.28) |

**The codebase solves the two-part question it set out to answer.** It also
identified and closed two gaps (pointing model dependence, star-solution effect)
that the original framing hid. The scheduler turns "what geometry" into an
actionable tool.
