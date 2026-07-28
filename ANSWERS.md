# ANSWERS.md — what the judges will ask

Answer honestly. A judge who catches one overstatement discounts everything
else you said.

---

## "How does the AI actually work?"

Three layers, deliberately kept separate.

**Layer 1 — hard constraints, in PostGIS.** A single SQL function,
`candidate_vehicles()`, filters on capacity, volume, trailer type, ADR permit,
temperature envelope, a GIST-indexed radius, and time feasibility — can this
truck physically reach the pickup before the window closes? Thousands of
vehicles become tens without a row entering Python. If a constraint can be
expressed in SQL, it lives in SQL.

**Layer 2 — weighted scoring, in Python, explainable.** Six components, each
normalised to [0,1]: proximity 0.28, backhaul 0.20, price fit 0.18, reliability
0.14, capacity fit 0.12, cargo affinity 0.08. They sum to exactly 1.0, so the
total is a genuine probability-scale number rather than an arbitrary index.
Every match stores its full breakdown and a list of reason keys.

**Layer 3 — global assignment.** Greedy matching is locally optimal and
globally wasteful: two loads fight over the same truck and the loser gets
something 200 km away. We build a cost matrix of `1 − score` and solve the
assignment problem with the Hungarian algorithm.

**It is not a neural network, and we do not claim it is.** It is constrained
optimisation with a transparent objective function. For this problem that is a
feature: a black box that cannot explain why it picked a truck does not get
used by dispatchers, and cannot be audited when it is wrong.

---

## "Is this real data?"

**No. It is a deterministic simulation** — 127 users, 90 vehicles, 321 loads,
200 delivered trips, generated from a fixed seed so the demo is identical every
run. The geography is real: actual Uzbek city coordinates and actual freight
corridors.

Two things to be precise about:

- **The engine is real.** The same code path runs on seeded data and would run
  on live data. Nothing about matching is faked or pre-computed.
- **The score-vs-acceptance chart is not evidence.** It describes the seeded
  history. It demonstrates the metric we would track; it is not a validation
  study. The API says so in its own payload (`methodology.data_basis`).

The 40% empty-running figure is the widely cited industry estimate for the
region, not our measurement.

---

## "What is your data moat?"

Honestly: **we do not have one yet, and anyone claiming otherwise on day three
is lying.**

What compounds if this gets used:

1. **Completed trips per corridor** teach real transit times and real seasonal
   rate curves. Nobody can buy that; it accrues only from operating.
2. **Acceptance behaviour** turns the hand-tuned weights into learned ones. We
   already log every match with its full breakdown and outcome — that dataset
   is the training set for a ranking model, and the schema was designed for it
   from the start.
3. **Verified carrier reliability** is the asset shippers actually pay for.

The engine is replicable. The behavioural record is not.

---

## "How does this scale past 10,000 trucks?"

Layer 1 is a GIST-indexed spatial query — logarithmic, not linear. It is
already the cheap part.

Measured on the demo box: 22 candidates evaluated, **143 ms cold, 1.5 ms
cached**, against a 400 ms budget. Stage timings are logged separately
(filter / score / persist) so we know where the time goes.

The real limit is Layer 3. The Hungarian algorithm is O(n³); at a few thousand
simultaneous loads it needs sharding by corridor, which is natural because
freight is geographically clustered anyway — a Tashkent–Bukhara load never
competes with a Nukus–Urgench truck. Layer 3 also runs as a batch cycle, not
on the request path, so it can take seconds without a user waiting.

Layers 1 and 2 scale horizontally today: read replicas plus the existing Redis
cache.

---

## "What is the business model?"

Take rate on matched freight — target 3–5% of the agreed price, charged to the
carrier, who is the party whose economics we improve.

Unit economics on a Tashkent–Bukhara backhaul from the seeded data:
a load matched at ~2.5M so'm yields ~100k so'm at 4%. The carrier captures a
leg that would have earned zero. That is the entire pitch: we are not taking a
cut of their existing revenue, we are selling them revenue that did not exist.

Secondary line: the trade layer. Bundling goods and transport gives a second
take point on the commerce side, and it is the harder thing to copy.

**We have not taken a payment.** Payments, escrow and invoicing are explicitly
out of scope for this build.

---

## "What is the regulatory position on freight brokerage in Uzbekistan?"

We operate as a matching platform, not a carrier. We do not hold the freight,
issue the transport document, or assume cargo liability — those stay with the
carrier and the shipper, as in any brokerage.

Operating for real requires: registration as a legal entity, VAT registration,
and compliance with e-TIR/e-CMR documentation as digital consignment notes roll
out. ADR-classified cargo requires the *carrier* to hold the permit — we
enforce that as a hard constraint in Layer 1 rather than a warning, which is
stricter than most brokers.

**This is the area where we need counsel before a pilot**, and we would rather
say that than guess at it in front of you.

---

## "Why won't incumbents just copy this?"

They can copy the engine. It is three layers of well-understood techniques, and
we would rather be honest about that than pretend it is magic.

What is harder:

- **The problem framing.** Every competitor optimises "find a truck near this
  load". We optimise "find a load for a truck that is already driving that way
  empty". Same data, inverted objective, and it is the inversion that creates
  value out of nothing.
- **Explainability as a product decision.** Dispatchers do not adopt tools they
  cannot argue with. Retrofitting reasoning onto a model trained as a black box
  is genuinely hard.
- **The trade layer.** Bundling goods with transport requires both sides of a
  marketplace. An incumbent freight board has carriers but no sellers.

The honest answer: our defensibility is execution speed and the behavioural
data that accrues from being used first.

---

## "What's broken / what would you do next?"

Say this plainly if asked — it reads as competence, not weakness.

- No payments, escrow, or e-signature.
- No real SMS gateway; OTP is stubbed for the demo.
- Road distance is great-circle × 1.32, not real routing. Good to a few percent
  on Uzbek intercity corridors, wrong in mountains.
- The fleet optimiser's improvement varies with market tightness — roughly
  5–23% on our data. We quote the number on screen, not a headline figure.
- Weights are hand-tuned, not learned. That is the first thing real usage fixes.

Next 90 days: one corridor, one regional carrier, real trips, and replace the
hand-tuned weights with a model trained on actual acceptances.
