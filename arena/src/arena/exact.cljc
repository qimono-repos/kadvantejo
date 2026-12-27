(ns arena.exact
  "Exact ground state in pure Clojure: no PySCF, no Qiskit, no matrix library.

  The classical opponent, and an independent check of our references. It works on the
  same qubit Hamiltonian the contestants get. A Pauli string only flips bits and
  changes signs, so H is applied to the states with the right number of up and down
  electrons, and Lanczos finds the lowest eigenvalue.

  Qubit 0 is the least significant bit and the rightmost letter; even qubits are spin
  up, odd qubits are spin down.")

(defn- parity [x] (loop [x x p 0] (if (zero? x) p (recur (bit-and x (dec x)) (bit-xor p 1)))))
(defn- popcount [x] (loop [x x n 0] (if (zero? x) n (recur (bit-and x (dec x)) (inc n)))))

(defn- compile-pauli
  "P|b> = i^ny (-1)^parity(b & z) |b xor x>. Real Hamiltonians have even ny."
  [[label coeff]]
  (let [n (count label)
        label (mapv str label)
        mask (fn [letters] (reduce (fn [m i] (if (contains? letters (nth label i)) (bit-or m (bit-shift-left 1 (- n 1 i))) m))
                                   0 (range n)))
        ny (count (filter #{"Y"} label))]
    [(mask #{"X" "Y"}) (mask #{"Z" "Y"}) (if (= 2 (mod ny 4)) (- coeff) coeff)]))

(defn sector
  "Basis states with half of the electrons up and half down."
  [n electrons]
  (let [up (reduce #(bit-or %1 (bit-shift-left 1 %2)) 0 (range 0 n 2))
        k  (quot electrons 2)]
    (vec (for [b (range (bit-shift-left 1 n))
               :when (and (= k (popcount (bit-and b up))) (= electrons (popcount b)))]
           b))))

(defn matrix-rows
  "Sparse H: for each state, pairs [column value]."
  [paulis states]
  (let [index (zipmap states (range))
        by-flip (group-by first (map compile-pauli paulis))]
    (mapv (fn [b]
            (vec (for [[x terms] by-flip
                       :let [j (index (bit-xor b x))]
                       :when j
                       :let [v (reduce (fn [s [_ z c]] (if (zero? (parity (bit-and b z))) (+ s c) (- s c))) 0.0 terms)]
                       :when (> (abs v) 1e-13)]
                   [j v])))
          states)))

(defn- times [rows v] (mapv (fn [row] (reduce (fn [s [j a]] (+ s (* a (nth v j)))) 0.0 row)) rows))
(defn- dot [a b] (reduce + (map * a b)))
(defn- axpy [a x y] (mapv #(+ (* a %1) %2) x y))
(defn- scale [a x] (mapv #(* a %) x))

(defn- below
  "How many eigenvalues of the tridiagonal matrix lie below t (Sturm sequence)."
  [alphas betas t]
  (loop [[a & as] alphas, bs (cons 0.0 betas), q 1.0, n 0]
    (if (nil? a) n
        (let [b (first bs) d (- a t (/ (* b b) q)) d (if (zero? d) 1e-300 d)]
          (recur as (rest bs) d (if (neg? d) (inc n) n))))))

(defn- lowest [alphas betas]
  (let [r (+ (apply max (map abs alphas)) (* 2 (apply max 0.0 betas)))]
    (loop [lo (- r) hi r i 0]
      (if (= i 100) hi
          (let [mid (/ (+ lo hi) 2)]
            (if (pos? (below alphas betas mid)) (recur lo mid (inc i)) (recur mid hi (inc i))))))))

(defn ground-state-energy
  [{:keys [paulis n_qubits n_electrons]}]
  (let [states (sector n_qubits n_electrons)
        rows   (matrix-rows paulis states)
        start  (mapv #(/ 1.0 (+ 1 %)) (range (count states)))
        q0     (scale (/ 1.0 (Math/sqrt (dot start start))) start)]
    (loop [qs [q0] alphas [] betas [] last-e nil]
      (let [q  (peek qs)
            w  (times rows q)
            a  (dot w q)
            ;; Full reorthogonalization, twice: small problem, no ghost states.
            w  (reduce (fn [w q] (axpy (- (dot w q)) q w)) w (concat qs qs))
            b  (Math/sqrt (dot w w))
            alphas (conj alphas a)
            e  (lowest alphas betas)]
        (if (or (< b 1e-9) (= (count qs) (count states))
                (and last-e (> (count qs) 12) (< (abs (- e last-e)) 1e-12)))
          {:energy e :states (count states) :iterations (count alphas)}
          (recur (conj qs (scale (/ 1.0 b) w)) alphas (conj betas b) e))))))
