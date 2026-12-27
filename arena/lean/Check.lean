import Submission

/-!
The judge's own copy of the definitions and statements. If a team changed a statement, its
proof no longer fits here. `Submission.lean` is the team's file, put in place by
`judge/check_proof.py`.
-/

namespace Judge

variable {ι : Type*} [Fintype ι]

def IsState (p : ι → ℝ) : Prop := (∀ i, 0 ≤ p i) ∧ ∑ i, p i = 1
def energy (p E : ι → ℝ) : ℝ := ∑ i, p i * E i
def variance (p E : ι → ℝ) : ℝ := ∑ i, p i * (E i - energy p E) ^ 2

theorem weinstein {p E : ι → ℝ} (hp : IsState p) :
    ∃ i, |E i - energy p E| ≤ √(variance p E) :=
  Entry.weinstein hp

theorem temple {p E : ι → ℝ} (hp : IsState p) {E₀ ε : ℝ}
    (hlevels : ∀ i, E i = E₀ ∨ ε ≤ E i) (hE₀ : E₀ ≤ ε) (hbelow : energy p E < ε) :
    energy p E - variance p E / (ε - energy p E) ≤ E₀ :=
  Entry.temple hp hlevels hE₀ hbelow

end Judge

#print axioms Judge.weinstein
#print axioms Judge.temple
#print axioms Entry.ours
#check @Entry.ours
