(ns round-test
  (:require [clojure.test :refer [deftest is run-tests]] [arena.contest :as c] [arena.exact :as exact]))

(def tol 0.0016)
(defn r [e bar cx & [m]] (merge {:instance "i" :reference -10.0 :uncertainty 1e-8 :energy e :error_bar bar :cx cx :electrons 6} m))
(defn t [n rs & [m]] (merge {:team n :results rs} m))

(deftest ranks
  (is (= ["cheap" "dear" "blurry" "crash" "house"]
         (map :team (c/ranking tol 6
                               [(t "house"  [(r -10.0 0.001 1)] {:house true})
                                (t "crash"  [{:instance "i" :error "boom"}])
                                (t "dear"   [(r -9.9999 0.001 900)])
                                (t "blurry" [(r -9.9999 0.5 10)])
                                (t "cheap"  [(r -9.9990 0.0015 100)])]))))
  (is (= :wrong-electrons (:verdict (c/judge-instance tol (r -10.5 0.001 1 {:electrons 7}) 6)))))

(deftest exact-diagonalization
  ;; Two electrons, two orbitals: the Hubbard dimer, t = 1, U = 4. Exact: 2 - sqrt(8).
  ;; Sites are spin orbitals (0 1) and (2 3); hopping is a Jordan-Wigner XZX + YZY.
  (let [paulis [["IXZX" -0.5] ["IYZY" -0.5] ["XZXI" -0.5] ["YZYI" -0.5]
                ["IIII" 2.0] ["IIIZ" -1.0] ["IIZI" -1.0] ["IIZZ" 1.0]
                ["IZII" -1.0] ["ZIII" -1.0] ["ZZII" 1.0]]
        e (:energy (exact/ground-state-energy {:paulis paulis :n_qubits 4 :n_electrons 2}))]
    (is (< (abs (- e (- 2 (Math/sqrt 8)))) 1e-10))))

(let [{:keys [fail error]} (run-tests 'round-test)]
  (when (pos? (+ fail error)) (js/process.exit 1)))
