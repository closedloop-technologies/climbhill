# Case Study: GeoField Bracket as a Tool Shadow

Source: <https://github.com/connorkapoor/geofield-bracket>

GeoField is a narrow, inspectable example of verified generative engineering
for shelf-style L-brackets. It combines:

- a parametric bracket family
- a learned design agent that proposes parameters
- closed-form structural sizing that can override the proposal
- exact constructive geometry
- a learned shared representation that predicts stress, deflection, thickness,
  and machinability
- an immersed finite-element solver used as the authoritative verifier

Its reported held-out results include candidate evaluation of roughly two
seconds for four designs versus approximately four minutes of raw solver time.
The interactive preview path is reported at roughly half a second. The
surrogate is used for ranking; the actual solver is used for the number that
should be trusted.

## Why it is a Tool Shadow

The learned field model gives the design agent a fast approximation of
functional properties that are not directly visible from geometry. It lets the
system compare more candidates before paying for a real finite-element solve.

The authority boundary remains explicit:

```text
learned proposal       -> advisory
closed-form sizing     -> deterministic constraint
exact CSG geometry     -> authoritative geometry
learned field model    -> approximate functional perception
finite-element solver  -> authoritative software verification
physical test          -> not supplied by this case study
```

## Lessons for ClimbHill

1. **Narrow validity envelopes are useful.** One constrained family can support
   a valuable shadow before a general engineering model exists.
2. **Give the model engineering features.** Moment, section modulus, and other
   exact quantities can improve sample efficiency.
3. **Predict wide-range quantities in an appropriate space.** GeoField reports
   that a raw-pascal stress head collapsed, while log-space prediction was the
   corrective direction.
4. **Carry scale and units with every artifact.** A documented normalization
   bug made a roughly 200 mm bracket behave like a much larger part and
   understated stress by about two orders of magnitude.
5. **Do not assume an analysis latent is a generation latent.** GeoField's
   free-form latent generation produced invalid shapes even though
   reconstruction worked.
6. **The optimizer will find errors.** The shadow must rank and guide; a
   separate policy must require authoritative verification.

## Limitations

The repository describes a research demonstrator with one bracket family,
linear static elasticity, isotropic materials, one load case per evaluation,
and a narrow manufacturing analysis. It does not cover fatigue, buckling,
contact, bolt preload, thermal behavior, or physical fit testing.

Its published Stage B checkpoint also carries a calibration warning: spatial
patterns and ranking may be useful while absolute stress magnitudes are not
presented as trustworthy.

## Licensing boundary

GeoField is AGPL-3.0. ClimbHill records it as prior art and a case study; this
resource does not copy implementation code. Reusing or combining code in a
differently licensed product requires a deliberate licensing decision.
