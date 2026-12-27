import Mathlib

/-!
# The Lean challenge of round 1

Keep the definitions and the two statements exactly as they are. Replace each `sorry`
with a proof, then add your own theorem at the end. Hand the whole file in as `proof.lean`.

A state is described by what a perfect energy measurement would give: the exact energy
levels `E i`, and the probability `p i` of finding each one.
-/

namespace Entry

variable {ι : Type*} [Fintype ι]

/-- `p` is a probability distribution. -/
def IsState (p : ι → ℝ) : Prop := (∀ i, 0 ≤ p i) ∧ ∑ i, p i = 1

/-- The energy that the judge measures. -/
def energy (p E : ι → ℝ) : ℝ := ∑ i, p i * E i

/-- The energy variance, `⟨H²⟩ - ⟨H⟩²`, written around the mean. -/
def variance (p E : ι → ℝ) : ℝ := ∑ i, p i * (E i - energy p E) ^ 2

/-- Worked example, the variational principle: no state lies below the lowest level. -/
theorem variational {p E : ι → ℝ} (hp : IsState p) {E₀ : ℝ} (h : ∀ i, E₀ ≤ E i) :
    E₀ ≤ energy p E := by
  calc E₀ = ∑ i, p i * E₀ := by rw [← Finset.sum_mul, hp.2, one_mul]
    _ ≤ ∑ i, p i * E i :=
      Finset.sum_le_sum fun i _ => mul_le_mul_of_nonneg_left (h i) (hp.1 i)

/-- 1. Weinstein: some exact level lies within one standard deviation of the measured
energy. It does not say that this level is the lowest one. -/
theorem weinstein {p E : ι → ℝ} (hp : IsState p) :
    ∃ i, |E i - energy p E| ≤ √(variance p E) := by
  sorry

/-- 2. Temple: a lower bound for the ground energy `E₀`, if every other level is at least
`ε` and the measured energy is below `ε`. -/
theorem temple {p E : ι → ℝ} (hp : IsState p) {E₀ ε : ℝ}
    (hlevels : ∀ i, E i = E₀ ∨ ε ≤ E i) (hE₀ : E₀ ≤ ε) (hbelow : energy p E < ε) :
    energy p E - variance p E / (ε - energy p E) ≤ E₀ := by
  sorry

/-! 3. Your own theorem goes here: one claim that your paper uses, about your circuit or
your error bar. Name it `ours`. -/

end Entry
